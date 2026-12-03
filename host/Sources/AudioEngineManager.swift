import Foundation
import AVFoundation
import AudioToolbox
import CoreAudio
import CoreAudioKit
import AppKit

@objc protocol AUCocoaUIBaseProtocol {
    func uiView(forAudioUnit inAudioUnit: AudioUnit, in inPreferredSize: NSSize) -> NSView?
}

public class AudioEngineManager: NSObject {
    public static let shared = AudioEngineManager()
    
    private let engine = AVAudioEngine()
    private var serumAudioUnit: AVAudioUnit?
    private var voices: [AVAudioUnit] = []
    private var voiceParameters: [[String: AUParameter]] = []
    private let outputGain = AVAudioMixerNode()
    private let space = AVAudioUnitReverb()
    private let echo = AVAudioUnitDelay()
    private var pluginWindows: [Int: NSWindow] = [:]
    private var pendingWindows = Set<Int>()
    private var pluginViewControllers: [Int: NSViewController] = [:]
    private var isMuted = false
    private var savedVolume: Float = 1.0
    private var activeRootNote: UInt8? = nil
    
    // State-loading guard; automation notifications use AU originator tokens.
    fileprivate var isProgrammaticUpdate = false
    private var observerTokens: [Int: AUParameterObserverToken] = [:]
    private var lastUserLogTime: [String: TimeInterval] = [:]
    
    // Parameter dictionary cached by display name (case-insensitive)
    private var parameterMap: [String: AUParameter] = [:]
    
    private func fourCharCode(_ string: String) -> FourCharCode {
        var result: FourCharCode = 0
        for char in string.utf8.prefix(4) {
            result = (result << 8) | FourCharCode(char)
        }
        return result
    }
    
    public func start(completion: @escaping (Bool, String) -> Void) {
        var desc = AudioComponentDescription(
            componentType: fourCharCode("aumu"),
            componentSubType: fourCharCode("Xf2X"),
            componentManufacturer: fourCharCode("XFER"),
            componentFlags: 0,
            componentFlagsMask: 0
        )
        
        guard let comp = AudioComponentFindNext(nil, &desc) else {
            completion(false, "Could not find Serum 2 AudioComponent.")
            return
        }
        
        var name: Unmanaged<CFString>?
        AudioComponentCopyName(comp, &name)
        let pluginName = name?.takeRetainedValue() as String? ?? "Serum 2"
        
        AVAudioUnit.instantiate(with: desc, options: .loadInProcess) { [weak self] unit, error in
            guard let self = self else { return }
            if let error = error {
                completion(false, "Failed to instantiate \(pluginName): \(error.localizedDescription)")
                return
            }
            guard let unit = unit else {
                completion(false, "AudioUnit instantiation returned nil")
                return
            }
            
            self.serumAudioUnit = unit
            self.engine.attach(unit)
            self.voices = [unit]
            self.engine.connect(unit, to: self.engine.mainMixerNode, format: nil)
            
            // Index the initial parameter tree; observers are installed per instance.
            if let tree = unit.auAudioUnit.parameterTree {
                for p in tree.allParameters {
                    self.parameterMap[p.displayName.lowercased()] = p
                }
                print("✅ Indexed \(self.parameterMap.count) parameters for programmatic control")
                

            }
            
            do {
                try self.engine.start()
                self.savedVolume = 1.0
                
                // Automatically adapt when user switches audio devices or sample rate changes
                NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: self.engine, queue: .main) { [weak self] _ in
                    guard let self = self else { return }
                    print("🔄 Audio output configuration changed! Adapting AVAudioEngine...")
                    do {
                        if !self.engine.isRunning {
                            try self.engine.start()
                            print("✅ AVAudioEngine restarted on active output.")
                        }
                    } catch {
                        print("⚠️ Could not restart audio engine: \(error.localizedDescription)")
                    }
                }
                
                self.voiceParameters = [self.parameterMap]
                self.installObserver(layer: 0)
                self.loadAdditionalVoices(desc: desc, completion: completion)
            } catch {
                completion(false, "Failed to start AVAudioEngine: \(error.localizedDescription)")
            }
        }
    }
    
    // Each MIDI channel owns a separate patch and envelope. Serum is not multitimbral.
    private func loadAdditionalVoices(desc: AudioComponentDescription, completion: @escaping (Bool, String) -> Void) {
        if voices.count == 3 {
            engine.stop()
            engine.attach(echo)
            engine.attach(space)
            engine.attach(outputGain)
            echo.delayTime = 0.52
            echo.feedback = 35
            echo.lowPassCutoff = 3600
            echo.wetDryMix = 22
            space.loadFactoryPreset(.largeHall)
            space.wetDryMix = 48
            engine.disconnectNodeOutput(engine.mainMixerNode)
            engine.connect(engine.mainMixerNode, to: echo, format: nil)
            engine.connect(echo, to: space, format: nil)
            engine.connect(space, to: outputGain, format: nil)
            engine.connect(outputGain, to: engine.outputNode, format: nil)
            do { try engine.start(); completion(true, "Loaded three Serum 2 voices and spatial bus") }
            catch { completion(false, error.localizedDescription) }
            return
        }
        AVAudioUnit.instantiate(with: desc, options: .loadInProcess) { [weak self] unit, error in
            guard let self = self, let unit = unit else {
                completion(false, "Could not load Serum layer: \(String(describing: error))")
                return
            }
            self.engine.attach(unit)
            self.engine.connect(unit, to: self.engine.mainMixerNode, format: nil)
            self.voices.append(unit)
            var parameters: [String: AUParameter] = [:]
            for p in unit.auAudioUnit.parameterTree?.allParameters ?? [] {
                parameters[p.displayName.lowercased()] = p
                if p.address >= 7000000 && p.address <= 7007000 && p.address % 1000 == 0 {
                    parameters["macro \((p.address - 7000000) / 1000 + 1)"] = p
                }
            }
            self.voiceParameters.append(parameters)
            self.installObserver(layer: self.voices.count - 1)
            self.loadAdditionalVoices(desc: desc, completion: completion)
        }
    }

    private func installObserver(layer: Int) {
        guard let tree = voices[layer].auAudioUnit.parameterTree else { return }
        let token = tree.token(byAddingParameterObserver: { [weak self] address, value in
            guard let self = self, let parameter = tree.parameter(withAddress: address) else { return }
            // Originator tokens exclude our own writes, including delayed AU callbacks.
            self.handleUserParameterChange(param: parameter, value: value, layer: layer)
        })
        observerTokens[layer] = token
    }

    public var isReady: Bool { voices.count == 3 && engine.isRunning }

    public func loadState(path: String, layer: Int) -> Bool {
        guard voices.indices.contains(layer),
              let data = try? Data(contentsOf: URL(fileURLWithPath: path)),
              let state = try? PropertyListSerialization.propertyList(from: data, format: nil) as? [String: Any] else { return false }
        // Refuse the private state adapter on unvalidated plugin versions.
        guard let processor = voices[layer].auAudioUnit.fullState?["Processor State"] as? Data,
              processor.count >= 17, processor.prefix(9) == Data("XferJson\0".utf8) else { return false }
        let length = processor[9..<17].enumerated().reduce(UInt64(0)) { $0 | (UInt64($1.element) << ($1.offset * 8)) }
        guard length <= UInt64(processor.count - 17),
              let header = try? JSONSerialization.jsonObject(with: processor.subdata(in: 17..<(17 + Int(length)))) as? [String: Any],
              header["productVersion"] as? String == "2.1.5" else {
            print("Sound bank requires the validated Serum 2.1.5 state format")
            return false
        }
        isProgrammaticUpdate = true
        defer { isProgrammaticUpdate = false }
        if let token = observerTokens.removeValue(forKey: layer) {
            voices[layer].auAudioUnit.parameterTree?.removeParameterObserver(token)
        }
        voices[layer].auAudioUnit.fullState = state
        // Loading FX may change the parameter tree. Refresh before observing it.
        var parameters: [String: AUParameter] = [:]
        for p in voices[layer].auAudioUnit.parameterTree?.allParameters ?? [] {
            parameters[p.displayName.lowercased()] = p
                if p.address >= 7000000 && p.address <= 7007000 && p.address % 1000 == 0 {
                    parameters["macro \((p.address - 7000000) / 1000 + 1)"] = p
                }
        }
        voiceParameters[layer] = parameters
        if layer == 0 { parameterMap = parameters }
        installObserver(layer: layer)
        return true
    }

    public func stop() {
        activeRootNote = nil
        for channel in UInt8(0)...UInt8(2) { allNotesOff(channel: channel) }
        engine.stop()
    }
    
    public func setMuted(_ muted: Bool) {
        isMuted = muted
        if muted {
            outputGain.outputVolume = 0.0
        } else {
            outputGain.outputVolume = savedVolume
        }
    }
    
    public func isCurrentlyMuted() -> Bool {
        return isMuted
    }
    
    public func setVolume(_ volume: Float) {
        let clamped = max(0.0, min(1.0, volume))
        savedVolume = clamped
        if !isMuted {
            outputGain.outputVolume = clamped
        }
    }
    
    // MARK: - Real-Time User Interface Interaction Handler
    
    fileprivate func handleUserParameterChange(param: AUParameter, value: Float, layer: Int) {
        IPCServer.shared.broadcast(event: [
            "event": "param_changed", "channel": layer,
            "name": (param.address >= 7000000 && param.address <= 7007000 && param.address % 1000 == 0)
                ? "Macro \((param.address - 7000000) / 1000 + 1)" : param.displayName,
            "value": Double(value)
        ])
    }

    // MARK: - Programmatic Parameter Control (Knobs, Sliders, Switches)
    
    @discardableResult
    public func setParameter(name: String, value: Float, layer: Int = 0) -> Bool {
        guard value.isFinite, voiceParameters.indices.contains(layer),
              let p = voiceParameters[layer][name.lowercased()] else { return false }
        isProgrammaticUpdate = true
        defer { isProgrammaticUpdate = false }
        p.setValue(p.minValue + max(0, min(1, value)) * (p.maxValue - p.minValue),
                   originator: observerTokens[layer])
        return true
    }

    public func getParameter(name: String, layer: Int = 0) -> Float? {
        guard voiceParameters.indices.contains(layer) else { return nil }
        return voiceParameters[layer][name.lowercased()]?.value
    }

    // MARK: - MIDI Routing
    
    public func noteOn(note: UInt8, velocity: UInt8, channel: UInt8 = 0) {
        guard voices.indices.contains(Int(channel)) else { return }
        let unit = voices[Int(channel)]
        if channel == 2 {
            if let prev = activeRootNote, prev != note {
                let offStatus = UInt32(0x80 | (channel & 0x0F))
                MusicDeviceMIDIEvent(unit.audioUnit, offStatus, UInt32(prev), 0, 0)
            }
            activeRootNote = note
        }
        let status = UInt32(0x90 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, UInt32(note), UInt32(velocity), 0)

    }
    
    public func noteOff(note: UInt8, velocity: UInt8 = 0, channel: UInt8 = 0) {
        guard voices.indices.contains(Int(channel)) else { return }
        let unit = voices[Int(channel)]
        if channel == 2 && activeRootNote == note {
            activeRootNote = nil
        }
        let status = UInt32(0x80 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, UInt32(note), UInt32(velocity), 0)

    }
    
    public func controlChange(controller: UInt8, value: UInt8, channel: UInt8 = 0) {
        guard voices.indices.contains(Int(channel)) else { return }
        let unit = voices[Int(channel)]
        let status = UInt32(0xB0 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, UInt32(controller), UInt32(value), 0)

    }
    
    public func setMacro(index: Int, normalizedValue: Float, channel: UInt8 = 0) {
        _ = setParameter(name: "Macro \(index)", value: normalizedValue, layer: Int(channel))
    }

    public func setFX(reverbMix: Float, delayMix: Float) {
        space.wetDryMix = max(0, min(0.85, reverbMix)) * 100
        echo.wetDryMix = max(0, min(0.50, delayMix)) * 100
    }

    public func pitchBend(value: UInt16, channel: UInt8 = 0) {
        guard voices.indices.contains(Int(channel)) else { return }
        let unit = voices[Int(channel)]
        let status = UInt32(0xE0 | (channel & 0x0F))
        let lsb = UInt32(value & 0x7F)
        let msb = UInt32((value >> 7) & 0x7F)
        MusicDeviceMIDIEvent(unit.audioUnit, status, lsb, msb, 0)

    }
    
    public func allNotesOff(channel: UInt8 = 0) {
        if channel == 2 {
            activeRootNote = nil
        }
        guard voices.indices.contains(Int(channel)) else { return }
        let unit = voices[Int(channel)]
        let status = UInt32(0xB0 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, 123, 0, 0)
        MusicDeviceMIDIEvent(unit.audioUnit, status, 120, 0, 0)

    }
    
    // MARK: - Serum GUI Window
    
    public func instanceInfo() -> [[String: Any]] {
        return voices.indices.map { layer in
            ["channel": layer, "name": ["Aurora", "Prism", "Root"][layer],
             "window_visible": pluginWindows[layer]?.isVisible ?? false,
             "window_title": pluginWindows[layer]?.title ?? ""]
        }
    }

    public func togglePluginWindow(layer: Int = 0) {
        DispatchQueue.main.async { [weak self] in
            guard let self = self else { return }
            if let win = self.pluginWindows[layer], win.isVisible {
                win.orderOut(nil)
                return
            }
            self.showPluginWindow(layer: layer)
        }
    }
    
    public func showPluginWindow(layer: Int = 0) {
        DispatchQueue.main.async { [weak self] in
            guard let self = self else { return }
            guard self.voices.indices.contains(layer) else {
                print("Cannot show window: Serum 2 is not loaded")
                return
            }
            
            let unit = self.voices[layer]
            if let win = self.pluginWindows[layer] {
                win.makeKeyAndOrderFront(nil)
                NSApp.activate(ignoringOtherApps: true)
                return
            }
            
            guard !self.pendingWindows.contains(layer) else { return }
            self.pendingWindows.insert(layer)
            unit.auAudioUnit.requestViewController { [weak self] (viewController: NSViewController?) in
                guard let self = self else { return }
                DispatchQueue.main.async {
                    self.pendingWindows.remove(layer)
                    if let vc = viewController {
                        self.pluginViewControllers[layer] = vc
                        self.presentWindow(with: vc.view, controller: vc, layer: layer)
                    } else {
                        self.loadAUv2UI(audioUnit: unit.audioUnit, layer: layer)
                    }
                }
            }
        }
    }
    
    private func loadAUv2UI(audioUnit: AudioUnit, layer: Int) {
        var propertySize: UInt32 = 0
        var isWritable: DarwinBoolean = false
        let status = AudioUnitGetPropertyInfo(
            audioUnit,
            kAudioUnitProperty_CocoaUI,
            kAudioUnitScope_Global,
            0,
            &propertySize,
            &isWritable
        )
        
        guard status == noErr, propertySize > 0 else {
            print("AUv2 Cocoa UI property not found (status \(status))")
            return
        }
        
        let rawData = malloc(Int(propertySize))!
        defer { free(rawData) }
        
        var size = propertySize
        let getStatus = AudioUnitGetProperty(
            audioUnit,
            kAudioUnitProperty_CocoaUI,
            kAudioUnitScope_Global,
            0,
            rawData,
            &size
        )
        
        guard getStatus == noErr else {
            print("Failed to get AUv2 Cocoa UI (status \(getStatus))")
            return
        }
        
        let cocoaInfo = rawData.bindMemory(to: AudioUnitCocoaViewInfo.self, capacity: 1).pointee
        let bundleURL = cocoaInfo.mCocoaAUViewBundleLocation.takeRetainedValue() as URL
        guard let bundle = Bundle(url: bundleURL) else { return }
        let className = cocoaInfo.mCocoaAUViewClass.takeRetainedValue() as String
        
        guard let factoryClass = bundle.classNamed(className) as? NSObject.Type else {
            print("Failed to load factory class: \(className)")
            return
        }
        
        let factory = factoryClass.init()
        let selectorWithSize = NSSelectorFromString("uiViewForAudioUnit:withSize:")
        let selectorInSize = NSSelectorFromString("uiViewForAudioUnit:inSize:")
        let selector = factory.responds(to: selectorWithSize) ? selectorWithSize : (factory.responds(to: selectorInSize) ? selectorInSize : nil)
        
        if let sel = selector {
            let prefSize = NSSize(width: 800, height: 600)
            if let method = class_getInstanceMethod(factoryClass, sel) {
                typealias Function = @convention(c) (AnyObject, Selector, AudioUnit, NSSize) -> AnyObject?
                let function = unsafeBitCast(method_getImplementation(method), to: Function.self)
                if let viewObj = function(factory, sel, audioUnit, prefSize) as? NSView {
                    self.presentWindow(with: viewObj, controller: nil, layer: layer)
                }
            }
        }
    }
    
    private func presentWindow(with view: NSView, controller: NSViewController? = nil, layer: Int) {
        let contentRect = NSRect(x: 100, y: 100, width: max(view.frame.width, 850), height: max(view.frame.height, 550))
        let window = NSWindow(
            contentRect: contentRect,
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Serum 2 — \(["Aurora · Pad", "Prism · Plucks", "Root · Bass"][layer])"
        window.isReleasedWhenClosed = false
        if let controller = controller {
            window.contentViewController = controller
        } else {
            window.contentView = view
        }
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        self.pluginWindows[layer] = window
    }
}

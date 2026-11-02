import Foundation
import AVFoundation
import AudioToolbox
import CoreAudio
import CoreAudioKit
import AppKit

@objc protocol AUCocoaUIBaseProtocol {
    func uiView(forAudioUnit inAudioUnit: AudioUnit, in inPreferredSize: NSSize) -> NSView?
}

private class ParamWatcher: NSObject {
    weak var manager: AudioEngineManager?
    
    init(manager: AudioEngineManager) {
        self.manager = manager
    }
    
    override func observeValue(forKeyPath keyPath: String?, of object: Any?, change: [NSKeyValueChangeKey : Any]?, context: UnsafeMutableRawPointer?) {
        guard let manager = manager, !manager.isProgrammaticUpdate else { return }
        guard let param = object as? AUParameter else { return }
        manager.handleUserParameterChange(param: param)
    }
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
    private var pluginWindow: NSWindow?
    private var pluginViewController: NSViewController?
    private var isMuted = false
    private var savedVolume: Float = 1.0
    
    // Tracks when parameters are modified via IPC vs by user in the UI
    fileprivate var isProgrammaticUpdate = false
    private var paramWatcher: ParamWatcher?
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
            
            // Index the parameter tree and install real-time UI interaction listeners
            if let tree = unit.auAudioUnit.parameterTree {
                for p in tree.allParameters {
                    self.parameterMap[p.displayName.lowercased()] = p
                }
                print("✅ Indexed \(self.parameterMap.count) parameters for programmatic control")
                
                let watcher = ParamWatcher(manager: self)
                self.paramWatcher = watcher
                for p in tree.allParameters {
                    p.addObserver(watcher, forKeyPath: "value", options: [.new], context: nil)
                }
                print("👀 Installed real-time UI interaction listeners across \(tree.allParameters.count) Serum parameters")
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
            echo.delayTime = 0.43
            echo.feedback = 28
            echo.lowPassCutoff = 4200
            echo.wetDryMix = 12
            space.loadFactoryPreset(.largeHall)
            space.wetDryMix = 24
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
            }
            self.voiceParameters.append(parameters)
            self.loadAdditionalVoices(desc: desc, completion: completion)
        }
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
        voices[layer].auAudioUnit.fullState = state
        return true
    }

    public func stop() {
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
    
    fileprivate func handleUserParameterChange(param: AUParameter) {
        let name = param.displayName
        let val = param.value
        
        
        let now = Date().timeIntervalSince1970
        let last = lastUserLogTime[name] ?? 0
        if (now - last) > 0.35 {
            lastUserLogTime[name] = now
            print("🎛️ [UI Interaction] User adjusted '\(name)' to \(String(format: "%.3f", val)) — broadcasting to engine")
        }
        
        IPCServer.shared.broadcast(event: [
            "event": "param_changed",
            "name": name,
            "value": Double(val)
        ])
    }
    
    // MARK: - Programmatic Parameter Control (Knobs, Sliders, Switches)
    
    @discardableResult
    public func setParameter(name: String, value: Float, layer: Int = 0) -> Bool {
        guard value.isFinite, voiceParameters.indices.contains(layer),
              let p = voiceParameters[layer][name.lowercased()] else { return false }
        isProgrammaticUpdate = true
        defer { isProgrammaticUpdate = false }
        p.value = p.minValue + max(0, min(1, value)) * (p.maxValue - p.minValue)
        return true
    }

    public func getParameter(name: String) -> Float? {
        return parameterMap[name.lowercased()]?.value
    }

    // MARK: - MIDI Routing
    
    public func noteOn(note: UInt8, velocity: UInt8, channel: UInt8 = 0) {
        guard voices.indices.contains(Int(channel)) else { return }
        let unit = voices[Int(channel)]
        let status = UInt32(0x90 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, UInt32(note), UInt32(velocity), 0)

    }
    
    public func noteOff(note: UInt8, velocity: UInt8 = 0, channel: UInt8 = 0) {
        guard voices.indices.contains(Int(channel)) else { return }
        let unit = voices[Int(channel)]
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
        space.wetDryMix = max(0, min(0.45, reverbMix)) * 100
        echo.wetDryMix = max(0, min(0.30, delayMix)) * 100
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
        guard voices.indices.contains(Int(channel)) else { return }
        let unit = voices[Int(channel)]
        let status = UInt32(0xB0 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, 123, 0, 0)
        MusicDeviceMIDIEvent(unit.audioUnit, status, 120, 0, 0)

    }
    
    // MARK: - Serum GUI Window
    
    public func togglePluginWindow() {
        DispatchQueue.main.async { [weak self] in
            guard let self = self else { return }
            if let win = self.pluginWindow, win.isVisible {
                win.orderOut(nil)
                return
            }
            self.showPluginWindow()
        }
    }
    
    public func showPluginWindow() {
        DispatchQueue.main.async { [weak self] in
            guard let self = self else { return }
            guard let unit = self.serumAudioUnit else {
                print("Cannot show window: Serum 2 is not loaded")
                return
            }
            
            if let win = self.pluginWindow {
                win.makeKeyAndOrderFront(nil)
                NSApp.activate(ignoringOtherApps: true)
                return
            }
            
            unit.auAudioUnit.requestViewController { [weak self] (viewController: NSViewController?) in
                guard let self = self else { return }
                DispatchQueue.main.async {
                    if let vc = viewController {
                        self.pluginViewController = vc
                        self.presentWindow(with: vc.view, controller: vc)
                    } else {
                        self.loadAUv2UI(audioUnit: unit.audioUnit)
                    }
                }
            }
        }
    }
    
    private func loadAUv2UI(audioUnit: AudioUnit) {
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
                    self.presentWindow(with: viewObj, controller: nil)
                }
            }
        }
    }
    
    private func presentWindow(with view: NSView, controller: NSViewController? = nil) {
        let contentRect = NSRect(x: 100, y: 100, width: max(view.frame.width, 850), height: max(view.frame.height, 550))
        let window = NSWindow(
            contentRect: contentRect,
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Serum 2 — Soundscape Host"
        window.isReleasedWhenClosed = false
        if let controller = controller {
            window.contentViewController = controller
        } else {
            window.contentView = view
        }
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        self.pluginWindow = window
    }
}

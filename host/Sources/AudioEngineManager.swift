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
                self.savedVolume = self.engine.mainMixerNode.outputVolume
                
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
                
                completion(true, "Loaded \(pluginName) and started AVAudioEngine")
            } catch {
                completion(false, "Failed to start AVAudioEngine: \(error.localizedDescription)")
            }
        }
    }
    
    public func stop() {
        allNotesOff()
        engine.stop()
    }
    
    public func setMuted(_ muted: Bool) {
        isMuted = muted
        if muted {
            allNotesOff()
            engine.mainMixerNode.outputVolume = 0.0
        } else {
            engine.mainMixerNode.outputVolume = savedVolume
        }
    }
    
    public func isCurrentlyMuted() -> Bool {
        return isMuted
    }
    
    public func setVolume(_ volume: Float) {
        let clamped = max(0.0, min(1.0, volume))
        savedVolume = clamped
        if !isMuted {
            engine.mainMixerNode.outputVolume = clamped
        }
    }
    
    // MARK: - Real-Time User Interface Interaction Handler
    
    fileprivate func handleUserParameterChange(param: AUParameter) {
        let name = param.displayName
        let val = param.value
        
        if name.lowercased() == "main vol" {
            self.savedVolume = val
        }
        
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
    public func setParameter(name: String, value: Float) -> Bool {
        isProgrammaticUpdate = true
        defer { isProgrammaticUpdate = false }
        
        guard let p = parameterMap[name.lowercased()] else {
            // Try fuzzy match
            if let match = parameterMap.first(where: { $0.key.contains(name.lowercased()) }) {
                let clamped = max(match.value.minValue, min(match.value.maxValue, value))
                match.value.value = clamped
                return true
            }
            print("⚠️ Parameter not found: '\(name)'")
            return false
        }
        let clamped = max(p.minValue, min(p.maxValue, value))
        p.value = clamped
        return true
    }
    
    public func getParameter(name: String) -> Float? {
        if let p = parameterMap[name.lowercased()] {
            return p.value
        }
        return parameterMap.first(where: { $0.key.contains(name.lowercased()) })?.value.value
    }
    
    // MARK: - MIDI Routing
    
    public func noteOn(note: UInt8, velocity: UInt8, channel: UInt8 = 0) {
        guard !isMuted, let unit = serumAudioUnit else { return }
        let status = UInt32(0x90 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, UInt32(note), UInt32(velocity), 0)
        if let schedule = unit.auAudioUnit.scheduleMIDIEventBlock {
            var bytes: [UInt8] = [UInt8(status), note, velocity]
            schedule(AUEventSampleTimeImmediate, 0, bytes.count, &bytes)
        }
    }
    
    public func noteOff(note: UInt8, velocity: UInt8 = 0, channel: UInt8 = 0) {
        guard let unit = serumAudioUnit else { return }
        let status = UInt32(0x80 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, UInt32(note), UInt32(velocity), 0)
        if let schedule = unit.auAudioUnit.scheduleMIDIEventBlock {
            var bytes: [UInt8] = [UInt8(status), note, velocity]
            schedule(AUEventSampleTimeImmediate, 0, bytes.count, &bytes)
        }
    }
    
    public func controlChange(controller: UInt8, value: UInt8, channel: UInt8 = 0) {
        guard let unit = serumAudioUnit else { return }
        let status = UInt32(0xB0 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, UInt32(controller), UInt32(value), 0)
        if let schedule = unit.auAudioUnit.scheduleMIDIEventBlock {
            var bytes: [UInt8] = [UInt8(status), controller, value]
            schedule(AUEventSampleTimeImmediate, 0, bytes.count, &bytes)
        }
    }
    
    public func setMacro(index: Int, normalizedValue: Float, channel: UInt8 = 0) {
        // Direct parameter tree update for instant Macro control inside Serum 2
        let macroName = "Macro \(index)"
        _ = setParameter(name: macroName, value: normalizedValue)
        
        // Also send MIDI CC for dual compatibility
        let val = UInt8(max(0, min(127, Int(normalizedValue * 127.0))))
        let ccMap: [Int: [UInt8]] = [
            1: [1, 20],
            2: [2, 21],
            3: [3, 22],
            4: [4, 23]
        ]
        if let ccs = ccMap[index] {
            for cc in ccs {
                controlChange(controller: cc, value: val, channel: channel)
            }
        }
    }
    
    public func setFX(reverbMix: Float, delayMix: Float) {
        // Serum 2 internal FX are configured directly inside Serum 2 / via Macros
    }
    
    public func pitchBend(value: UInt16, channel: UInt8 = 0) {
        guard let unit = serumAudioUnit else { return }
        let status = UInt32(0xE0 | (channel & 0x0F))
        let lsb = UInt32(value & 0x7F)
        let msb = UInt32((value >> 7) & 0x7F)
        MusicDeviceMIDIEvent(unit.audioUnit, status, lsb, msb, 0)
        if let schedule = unit.auAudioUnit.scheduleMIDIEventBlock {
            var bytes: [UInt8] = [UInt8(status), UInt8(lsb), UInt8(msb)]
            schedule(AUEventSampleTimeImmediate, 0, bytes.count, &bytes)
        }
    }
    
    public func allNotesOff(channel: UInt8 = 0) {
        guard let unit = serumAudioUnit else { return }
        let status = UInt32(0xB0 | (channel & 0x0F))
        MusicDeviceMIDIEvent(unit.audioUnit, status, 123, 0, 0)
        MusicDeviceMIDIEvent(unit.audioUnit, status, 120, 0, 0)
        if let schedule = unit.auAudioUnit.scheduleMIDIEventBlock {
            var b1: [UInt8] = [UInt8(status), 123, 0]
            var b2: [UInt8] = [UInt8(status), 120, 0]
            schedule(AUEventSampleTimeImmediate, 0, b1.count, &b1)
            schedule(AUEventSampleTimeImmediate, 0, b2.count, &b2)
        }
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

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
    private var delayNode: AVAudioUnitDelay?
    private var reverbNode: AVAudioUnitReverb?
    private var pluginWindow: NSWindow?
    private var isMuted = false
    private var savedVolume: Float = 1.0
    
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
            
            // Spatial FX processing rack: Serum 2 -> Ping-Pong Delay -> Cathedral/Large Hall Reverb -> Main Mixer
            let delay = AVAudioUnitDelay()
            delay.delayTime = 0.42
            delay.feedback = 48.0
            delay.lowPassCutoff = 4500.0
            delay.wetDryMix = 35.0 // Default 35% wet
            self.delayNode = delay
            self.engine.attach(delay)
            
            let reverb = AVAudioUnitReverb()
            reverb.loadFactoryPreset(.largeHall2)
            reverb.wetDryMix = 50.0 // Default 50% wet
            self.reverbNode = reverb
            self.engine.attach(reverb)
            
            self.engine.connect(unit, to: delay, format: nil)
            self.engine.connect(delay, to: reverb, format: nil)
            self.engine.connect(reverb, to: self.engine.mainMixerNode, format: nil)
            
            // Index the parameter tree
            if let tree = unit.auAudioUnit.parameterTree {
                for p in tree.allParameters {
                    self.parameterMap[p.displayName.lowercased()] = p
                }
                print("✅ Indexed \(self.parameterMap.count) parameters for programmatic control")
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
    
    // MARK: - Programmatic Parameter Control (Knobs, Sliders, Switches)
    
    @discardableResult
    public func setParameter(name: String, value: Float) -> Bool {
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
        
        // Spatial Audio DSP routing:
        // Macro 3 = Reverb Bloom (0.0 to 1.0 -> 0% to 100% wet)
        // Macro 4 = Delay Wash (0.0 to 1.0 -> 0% to 80% wet)
        if index == 3 {
            reverbNode?.wetDryMix = max(0.0, min(100.0, normalizedValue * 100.0))
        } else if index == 4 {
            delayNode?.wetDryMix = max(0.0, min(80.0, normalizedValue * 80.0))
        }
    }
    
    public func setFX(reverbMix: Float, delayMix: Float) {
        reverbNode?.wetDryMix = max(0.0, min(100.0, reverbMix * 100.0))
        delayNode?.wetDryMix = max(0.0, min(80.0, delayMix * 80.0))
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
                        self.presentWindow(with: vc.view)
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
        let selector = NSSelectorFromString("uiViewForAudioUnit:inSize:")
        if factory.responds(to: selector) {
            let prefSize = NSSize(width: 800, height: 600)
            if let method = class_getInstanceMethod(factoryClass, selector) {
                typealias Function = @convention(c) (AnyObject, Selector, AudioUnit, NSSize) -> AnyObject?
                let function = unsafeBitCast(method_getImplementation(method), to: Function.self)
                if let viewObj = function(factory, selector, audioUnit, prefSize) as? NSView {
                    self.presentWindow(with: viewObj)
                }
            }
        }
    }
    
    private func presentWindow(with view: NSView) {
        let contentRect = NSRect(x: 100, y: 100, width: max(view.frame.width, 850), height: max(view.frame.height, 550))
        let window = NSWindow(
            contentRect: contentRect,
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Serum 2 — Soundscape Host"
        window.isReleasedWhenClosed = false
        window.contentView = view
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        self.pluginWindow = window
    }
}

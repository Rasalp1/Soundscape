// Offline acceptance render: no audio device playback and no running-host mutation.
import Foundation
import AVFoundation
import AudioToolbox

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let planURL = URL(fileURLWithPath: CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "config/preview.json")
let plan = try JSONSerialization.jsonObject(with: Data(contentsOf: planURL)) as! [String: Any]
let engine = AVAudioEngine()
let format = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 2)!
let desc = AudioComponentDescription(componentType: 0x61756d75, componentSubType: 0x58663258, componentManufacturer: 0x58464552, componentFlags: 0, componentFlagsMask: 0)
var units: [AVAudioUnit] = []
var maps: [[String: AUParameter]] = []
for (i, name) in ["Aurora", "Prism", "Root"].enumerated() {
    var loaded = false
    var failure: Error?
    AVAudioUnit.instantiate(with: desc, options: .loadInProcess) { unit, error in
        if let unit = unit { units.append(unit) }
        failure = error
        loaded = true
    }
    while !loaded { RunLoop.current.run(until: Date().addingTimeInterval(0.01)) }
    if let failure = failure { throw failure }
    let unit = units[i]
    let data = try Data(contentsOf: root.appendingPathComponent("config/\(name).aupreset"))
    unit.auAudioUnit.fullState = try PropertyListSerialization.propertyList(from: data, format: nil) as? [String: Any]
    var map: [String: AUParameter] = [:]
    for p in unit.auAudioUnit.parameterTree!.allParameters {
        map[p.displayName] = p
        if p.address >= 7000000 && p.address <= 7007000 && p.address % 1000 == 0 {
            map["Macro \((p.address - 7000000) / 1000 + 1)"] = p
        }
    }
    maps.append(map)
    let patches = plan["patches"] as! [[String: Double]]
    for (name, value) in patches[i] {
        guard let p = map[name] else { fatalError("Missing parameter: \(name)") }
        p.value = Float(value)
    }
    engine.attach(unit)
    engine.connect(unit, to: engine.mainMixerNode, format: format)
}
let delay = AVAudioUnitDelay()
delay.delayTime = 0.52; delay.feedback = 35; delay.lowPassCutoff = 3600; delay.wetDryMix = 22
let reverb = AVAudioUnitReverb()
reverb.loadFactoryPreset(.largeHall); reverb.wetDryMix = 48
engine.attach(delay); engine.attach(reverb)
engine.connect(engine.mainMixerNode, to: delay, format: format)
engine.connect(delay, to: reverb, format: format)
engine.connect(reverb, to: engine.outputNode, format: format)
try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 1024)
try engine.start()
let output = URL(fileURLWithPath: CommandLine.arguments.count > 2 ? CommandLine.arguments[2] : "assets/Soundscape-preview.wav")
var file: AVAudioFile? = try AVAudioFile(forWriting: output, settings: format.settings)
let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: 1024)!
let events = plan["events"] as! [[String: Any]]
var eventIndex = 0
var peak: Float = 0
var energy = 0.0
var count = 0
let frames = Int64((plan["duration"] as? Double ?? 32) * 44100)
var failures = 0
var activeRootPreviewNote: Int? = nil
while engine.manualRenderingSampleTime < frames {
    let time = Double(engine.manualRenderingSampleTime) / 44100
    while eventIndex < events.count && (events[eventIndex]["time"] as! Double) <= time {
        let event = events[eventIndex]
        let layer = event["layer"] as! Int
        if let note = event["note"] as? Int {
            let velocity = event["velocity"] as! Int
            if layer == 2 {
                if velocity > 0 {
                    if let prev = activeRootPreviewNote, prev != note {
                        MusicDeviceMIDIEvent(units[2].audioUnit, 0x80, UInt32(prev), 0, 0)
                    }
                    activeRootPreviewNote = note
                } else if activeRootPreviewNote == note {
                    activeRootPreviewNote = nil
                }
            }
            MusicDeviceMIDIEvent(units[layer].audioUnit, velocity == 0 ? 0x80 : 0x90, UInt32(note), UInt32(velocity), 0)
        } else if let name = event["name"] as? String {
            maps[layer][name]?.value = Float(event["value"] as! Double)
        }
        eventIndex += 1
    }
    let nextFrame = eventIndex < events.count ? Int64((events[eventIndex]["time"] as! Double) * 44100) : frames
    let size = AVAudioFrameCount(max(1, min(1024, frames - engine.manualRenderingSampleTime, nextFrame - engine.manualRenderingSampleTime)))
    let status = try engine.renderOffline(size, to: buffer)
    if status == .success {
        failures = 0
        for ch in 0..<2 {
            for n in 0..<Int(buffer.frameLength) {
                let v = buffer.floatChannelData![ch][n]
                guard v.isFinite else { fatalError("Non-finite audio") }
                peak = max(peak, abs(v)); energy += Double(v * v); count += 1
            }
        }
        try file!.write(from: buffer)
    } else {
        failures += 1
        if failures > 100 { fatalError("Offline rendering stalled: \(status)") }
    }
}
engine.stop()
file = nil // Finalize RIFF lengths before a consumer reads the artifact.
print("Rendered \(output.path); peak=\(peak), RMS=\(sqrt(energy / Double(count)))")
if peak < 0.001 || peak >= 1 { fatalError("Silent or clipping render") }

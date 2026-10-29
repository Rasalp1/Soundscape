import Foundation
import AVFoundation
import AudioToolbox

func fourCharCode(_ string: String) -> FourCharCode {
    var result: FourCharCode = 0
    for char in string.utf8.prefix(4) {
        result = (result << 8) | FourCharCode(char)
    }
    return result
}

print(String(repeating: "=", count: 65))
print("🎵 LUSH SYNTHESIZER SOUNDSCAPE PLAYER")
print("   Direct CoreAudio output via Serum 2 AU")
print(String(repeating: "=", count: 65))

let desc = AudioComponentDescription(
    componentType: fourCharCode("aumu"),
    componentSubType: fourCharCode("Xf2X"),
    componentManufacturer: fourCharCode("XFER"),
    componentFlags: 0,
    componentFlagsMask: 0
)

let engine = AVAudioEngine()
let sema = DispatchSemaphore(value: 0)

AVAudioUnit.instantiate(with: desc, options: .loadInProcess) { unit, error in
    guard let unit = unit else {
        print("❌ Could not instantiate Serum 2: \(String(describing: error))")
        sema.signal()
        return
    }

    // Attach audio units and configure spatial delay + reverb chain
    let delayNode = AVAudioUnitDelay()
    delayNode.delayTime = 0.42
    delayNode.feedback = 48.0
    delayNode.lowPassCutoff = 4500.0
    delayNode.wetDryMix = 40.0

    let reverbNode = AVAudioUnitReverb()
    reverbNode.loadFactoryPreset(.largeHall2)
    reverbNode.wetDryMix = 55.0

    engine.attach(unit)
    engine.attach(delayNode)
    engine.attach(reverbNode)

    engine.connect(unit, to: delayNode, format: nil)
    engine.connect(delayNode, to: reverbNode, format: nil)
    engine.connect(reverbNode, to: engine.mainMixerNode, format: nil)

    do {
        try engine.start()
        print("✅ AVAudioEngine active on current system output device.")
    } catch {
        print("❌ Failed to start audio engine: \(error)")
        sema.signal()
        return
    }

    // Build parameter map
    var paramMap: [String: AUParameter] = [:]
    if let tree = unit.auAudioUnit.parameterTree {
        for p in tree.allParameters {
            paramMap[p.displayName.lowercased()] = p
        }
    }

    func setParam(_ name: String, _ value: Float) {
        if let p = paramMap[name.lowercased()] {
            p.value = max(p.minValue, min(p.maxValue, value))
        } else if let match = paramMap.first(where: { $0.key.contains(name.lowercased()) }) {
            match.value.value = max(match.value.minValue, min(match.value.maxValue, value))
        }
    }

    func sendNoteOn(_ note: UInt8, _ vel: UInt8 = 88) {
        MusicDeviceMIDIEvent(unit.audioUnit, 0x90, UInt32(note), UInt32(vel), 0)
        if let schedule = unit.auAudioUnit.scheduleMIDIEventBlock {
            var b: [UInt8] = [0x90, note, vel]
            schedule(AUEventSampleTimeImmediate, 0, b.count, &b)
        }
    }

    func sendNoteOff(_ note: UInt8) {
        MusicDeviceMIDIEvent(unit.audioUnit, 0x80, UInt32(note), 0, 0)
        if let schedule = unit.auAudioUnit.scheduleMIDIEventBlock {
            var b: [UInt8] = [0x80, note, 0]
            schedule(AUEventSampleTimeImmediate, 0, b.count, &b)
        }
    }

    // --- CONFIGURE LUSH SOUNDSCAPE SYNTHESIS ---
    print("\n🎛️  Configuring 9-Voice Unison (100% Blend), Sub/Canopy Octaves & Amp Envelope...")
    setParam("Main Vol", 0.90)
    setParam("Bus 1 Vol", 0.90)

    // Osc A: 9-voice detuned pad
    setParam("A Enable", 1.0)
    setParam("A Level", 0.85)
    setParam("A Unison", 0.60)        // 9-10 voices
    setParam("A Uni Detune", 0.25)    // Silky chorus spread
    setParam("A Uni Blend", 1.0)      // 100% unison blend
    setParam("A Uni Width", 1.0)      // 100% stereo panorama
    setParam("A Rand Phase", 1.0)     // 100% phase randomization (no clicky transient)
    setParam("A Position", 0.25)      // Warm analog saw table
    setParam("A Octave", 0.50)        // 0 st fundamental body
    setParam("A Warp", 0.0)           // Skip FM

    // Osc B: Glassy canopy shimmer layer (+1 Octave)
    setParam("B Enable", 1.0)
    setParam("B Level", 0.50)
    setParam("B Unison", 0.35)        // 5 voices
    setParam("B Uni Detune", 0.16)
    setParam("B Uni Blend", 1.0)      // 100% unison blend
    setParam("B Uni Width", 1.0)
    setParam("B Rand Phase", 1.0)
    setParam("B Position", 0.50)
    setParam("B Octave", 0.625)       // +1 Octave (+12 st) crystalline canopy

    // Sub & Textured Noise: Ground floor (-1 Octave)
    setParam("Sub Enable", 1.0)
    setParam("Sub Level", 0.45)
    setParam("Sub Shape", 0.0)        // Pure sine
    setParam("Sub Octave", 0.375)     // -1 Octave (-12 st) sub grounding
    setParam("Noise Enable", 1.0)
    setParam("Noise Level", 0.16)

    // Warm Ladder Filter 1
    setParam("Filter 1 On", 1.0)
    setParam("Filter 1 Type", 0.0093) // Ladder lowpass
    setParam("Filter 1 Freq", 0.68)
    setParam("Filter 1 Res", 0.18)
    setParam("Filter 1 Drive", 0.15)
    setParam("Filter 1 Wet", 1.0)
    setParam("Cutoff Rand", 0.20)

    // Amp Envelope: 1.8s slow swell and 4.5s natural dissolve
    setParam("Env 1 Attack", 0.56)    // ~1.8s swell
    setParam("Env 1 Decay", 0.55)
    setParam("Env 1 Sustain", 0.85)
    setParam("Env 1 Release", 0.68)   // ~4.5s dissolve
    setParam("Env 1 Atk Curve", 0.60)

    // Serum Internal FX Macros
    setParam("Macro 1", 0.15) // Warm tension
    setParam("Macro 2", 0.45) // Motion
    setParam("Macro 3", 0.85) // Reverb bloom
    setParam("Macro 4", 0.60) // Delay cross wash

    // --- PLAY LUSH MODAL PROGRESSION ---
    print("\n🎹 Playing Lush Soundscape Progression...")
    let chords: [(String, [UInt8], Double)] = [
        ("1. Cmaj9(#11) [Lydian Floating Wonder]", [48, 55, 64, 71, 74, 78], 7.0),
        ("2. Fmaj9 [Warm Harmonic Expansion]",      [53, 60, 64, 67, 69, 72, 76], 7.0),
        ("3. Am11 [Dorian Introspection]",         [57, 64, 67, 72, 74, 79], 7.0),
        ("4. Gsus2/B -> Cmaj9 [Celestial Bloom]",   [59, 67, 69, 74, 79], 7.5)
    ]

    var activeNotes: [UInt8] = []
    let startTime = Date().timeIntervalSince1970

    for (name, chord, duration) in chords {
        print("   ▶ \(name)...")
        var newNotes: [UInt8] = []
        for n in chord {
            sendNoteOn(n, 88)
            newNotes.append(n)
            Thread.sleep(forTimeInterval: 0.035) // Gentle strum
        }

        // Cross-dissolve: let old chord hold 0.6s into new chord
        Thread.sleep(forTimeInterval: 0.6)
        for old in activeNotes {
            sendNoteOff(old)
        }
        activeNotes = newNotes

        // Real-time coprime LFO modulation during chord hold
        let steps = Int((duration - 0.6) * 20.0)
        for _ in 0..<steps {
            let elapsed = Date().timeIntervalSince1970 - startTime
            // 0.07 Hz WT Pos, composite dual-LFO Filter Cutoff (0.11 Hz + 0.043 Hz ocean tide)
            let wt = Float(0.20 + 0.28 * (0.5 + 0.5 * sin(2.0 * .pi * 0.07 * elapsed)))
            let lfo1 = sin(2.0 * .pi * 0.11 * elapsed)
            let lfo2 = sin(2.0 * .pi * 0.043 * elapsed)
            let flt = Float(0.66 + 0.15 * (0.65 * lfo1 + 0.35 * lfo2))
            setParam("A Position", wt)
            setParam("Filter 1 Freq", flt)
            Thread.sleep(forTimeInterval: 0.05)
        }
    }

    print("\n✨ Releasing keys -> Reverb tail dissolve (5s)...")
    for n in activeNotes {
        sendNoteOff(n)
    }

    // Bloom reverb during tail
    for step in 0..<20 {
        let rev = Float(0.85 + 0.12 * (Double(step) / 20.0))
        setParam("Macro 3", rev)
        Thread.sleep(forTimeInterval: 0.25)
    }

    print("✅ Lush Soundscape complete.\n")
    sema.signal()
}

sema.wait()

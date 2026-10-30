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

    engine.attach(unit)
    engine.connect(unit, to: engine.mainMixerNode, format: nil)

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

    // --- CONFIGURE TRI-OSCILLATOR AMBIENT DRONE SYNTHESIS ---
    print("\n🎛️  Configuring Deep Ambient Drone Architecture (14-Voice Unison, High-Cut Ladder & Modulations)...")
    setParam("Main Vol", 0.88)
    setParam("Bus 1 Vol", 0.88)

    // Osc A: 14-voice warm saw bed
    setParam("A Enable", 1.0)
    setParam("A Level", 0.55)
    setParam("A Unison", 0.85)        // 13-14 voices (Massive Unison)
    setParam("A Uni Detune", 0.32)    // Wide chorus spread
    setParam("A Uni Blend", 0.72)     // Center fundamental anchor with detuned wings
    setParam("A Uni Width", 1.0)      // 100% stereo panorama
    setParam("A Uni WT Pos", 0.70)    // Wavetable position spread across unison
    setParam("A Uni Warp", 0.58)
    setParam("A Rand Phase", 1.0)     // 100% phase randomization (no clicky transient)
    setParam("A Position", 0.22)      // Warm analog saw table
    setParam("A Octave", 0.50)        // 0 st fundamental body
    setParam("A Warp", 0.0)
    setParam("A Fine", 0.50)
    setParam("A Pan", 0.50)

    // Osc B: Glassy canopy shimmer layer (+1 Octave)
    setParam("B Enable", 1.0)
    setParam("B Level", 0.30)         // Soft celestial shimmer
    setParam("B Unison", 0.65)        // 9-11 voices
    setParam("B Uni Detune", 0.24)
    setParam("B Uni Blend", 0.75)
    setParam("B Uni Width", 1.0)
    setParam("B Uni WT Pos", 0.68)
    setParam("B Rand Phase", 1.0)
    setParam("B Position", 0.45)
    setParam("B Octave", 0.625)       // +1 Octave (+12 st) crystalline canopy
    setParam("B Warp", 0.0)
    setParam("B Fine", 0.50)
    setParam("B Pan", 0.50)

    // Osc C: Atmospheric mid-resonance layer (12 voices, 0 st)
    setParam("C Enable", 1.0)
    setParam("C Level", 0.44)
    setParam("C Unison", 0.75)        // 11-13 voices
    setParam("C Uni Detune", 0.28)
    setParam("C Uni Blend", 0.74)
    setParam("C Uni Width", 1.0)
    setParam("C Uni WT Pos", 0.72)
    setParam("C Rand Phase", 1.0)
    setParam("C Position", 0.35)
    setParam("C Octave", 0.50)        // 0 st harmonic body
    setParam("C Warp", 0.0)
    setParam("C Fine", 0.50)
    setParam("C Pan", 0.50)

    // Sub & Textured Noise: Ground floor (-1 Octave)
    setParam("Sub Enable", 1.0)
    setParam("Sub Level", 0.34)
    setParam("Sub Shape", 0.0)        // Pure sine
    setParam("Sub Octave", 0.375)     // -1 Octave (-12 st) sub grounding
    setParam("Noise Enable", 1.0)
    setParam("Noise Level", 0.07)     // Delicate organic texture

    // Warm High-Cut Ladder Filter 1 with Binaural Stereo Spread
    setParam("Filter 1 On", 1.0)
    setParam("Filter 1 Type", 0.009345794) // Ladder lowpass (High-Cut)
    setParam("Filter 1 Freq", 0.28)   // Warm low-pass sitting low (~280-350 Hz)
    setParam("Filter 1 Res", 0.16)
    setParam("Filter 1 Drive", 0.14)
    setParam("Filter 1 Stereo", 0.65) // Binaural stereo cutoff offset
    setParam("Filter 1 Wet", 1.0)
    setParam("Cutoff Rand", 0.0)

    // Route all Oscillators through Filter 1
    setParam("A>Filter Balance", 0.0) // 100% to Filter 1
    setParam("B>Filter Balance", 0.0) // 100% to Filter 1
    setParam("C>Filter Balance", 0.0) // 100% to Filter 1
    setParam("Sub Osc>Filter Balance", 0.0)
    setParam("Noise>Filter Balance", 0.0)
    setParam("A>BUS1", 0.0)           // Do not bypass filter
    setParam("B>BUS1", 0.0)           // Do not bypass filter
    setParam("C>BUS1", 0.0)           // Do not bypass filter
    setParam("Filter 1>BUS1", 1.0)
    setParam("Bus 1 Vol", 0.90)

    // Amp Envelope: 2.8s swell and 7.5s cavernous dissolve
    setParam("Env 1 Attack", 0.65)    // ~2.8s swell
    setParam("Env 1 Decay", 0.60)
    setParam("Env 1 Sustain", 0.88)
    setParam("Env 1 Release", 0.76)   // ~7.5s dissolve
    setParam("Env 1 Atk Curve", 0.65)

    // Serum Internal FX Macros
    setParam("Macro 1", 0.10) // Warm tension
    setParam("Macro 2", 0.40) // Motion
    setParam("Macro 3", 0.90) // Cavernous Reverb bloom
    setParam("Macro 4", 0.62) // Delay wash

    // --- PLAY LUSH AMBIENT DRONE PROGRESSION ---
    print("\n🎹 Playing Lush Ambient Drone Soundscape...")
    
    // Continuous Root Pedal Drone (C2 = 36, G2 = 43)
    let pedalDrone: [UInt8] = [36, 43]
    for n in pedalDrone {
        sendNoteOn(n, 78)
        Thread.sleep(forTimeInterval: 0.050)
    }

    let chords: [(String, [UInt8], Double)] = [
        ("1. Cmaj9(#11) [Lydian Ethereal Wonder]", [48, 55, 62, 64, 66, 71, 74], 14.0),
        ("2. Fmaj9(add6) / C [Warm Oceanic Swell]", [45, 53, 60, 64, 67, 69, 72, 76], 14.0),
        ("3. Am9(11) / C [Dorian Introspective Space]", [45, 52, 57, 60, 62, 67, 71, 76], 14.0),
        ("4. Gsus2(add4) / C [Celestial Luminous Resolution]", [48, 55, 60, 62, 67, 69, 71, 74], 15.0)
    ]

    var activeNotes: [UInt8] = []
    let startTime = Date().timeIntervalSince1970

    for (name, chord, duration) in chords {
        print("   ▶ \(name)...")
        var newNotes: [UInt8] = []
        for n in chord {
            sendNoteOn(n, 78)
            newNotes.append(n)
            Thread.sleep(forTimeInterval: 0.040) // Gentle strum
        }

        // Generous 2.5s cross-dissolve: let old chord hold into new chord
        Thread.sleep(forTimeInterval: 2.5)
        for old in activeNotes {
            sendNoteOff(old)
        }
        activeNotes = newNotes

        // Continuous Multi-Rate Modulations during chord hold
        let steps = Int((duration - 2.5) * 20.0)
        for _ in 0..<steps {
            let elapsed = Date().timeIntervalSince1970 - startTime
            
            // 1. Primary Filter Respiratory Breathing (0.027 Hz & 0.013 Hz):
            let lfoFilterBreath = 0.65 * sin(2.0 * .pi * 0.027 * elapsed) + 0.35 * sin(2.0 * .pi * 0.013 * elapsed)
            let cutoff = Float(0.28 + 0.06 * lfoFilterBreath)
            
            // 2. Binaural Stereo Spread Wander (0.019 Hz):
            let stereoSpread = Float(0.65 + 0.07 * sin(2.0 * .pi * 0.019 * elapsed))
            
            // 3. Coprime WT Position Morphs:
            let wtA = Float(0.22 + 0.24 * (0.5 + 0.5 * sin(2.0 * .pi * 0.021 * elapsed)))
            let wtB = Float(0.35 + 0.25 * (0.5 + 0.5 * sin(2.0 * .pi * 0.033 * elapsed)))
            let wtC = Float(0.25 + 0.28 * (0.5 + 0.5 * sin(2.0 * .pi * 0.011 * elapsed)))
            
            // 4. Analog Micro-Pitch Drift:
            let driftA = Float(0.50 + 0.014 * sin(2.0 * .pi * 0.067 * elapsed))
            let driftB = Float(0.50 + 0.012 * sin(2.0 * .pi * 0.089 * elapsed))
            let driftC = Float(0.50 + 0.015 * sin(2.0 * .pi * 0.053 * elapsed))
            
            // 5. Spatial Panorama Micro-Wander:
            let panA = Float(0.50 + 0.05 * sin(2.0 * .pi * 0.031 * elapsed))
            let panB = Float(0.50 - 0.06 * sin(2.0 * .pi * 0.041 * elapsed))
            let panC = Float(0.50 + 0.04 * cos(2.0 * .pi * 0.023 * elapsed))
            
            setParam("Filter 1 Freq", cutoff)
            setParam("Filter 1 Stereo", stereoSpread)
            setParam("A Position", wtA)
            setParam("B Position", wtB)
            setParam("C Position", wtC)
            setParam("A Fine", driftA)
            setParam("B Fine", driftB)
            setParam("C Fine", driftC)
            setParam("A Pan", panA)
            setParam("B Pan", panB)
            setParam("C Pan", panC)
            setParam("Macro 2", Float(0.40 + 0.12 * lfoFilterBreath))
            
            Thread.sleep(forTimeInterval: 0.05)
        }
    }

    print("\n✨ Releasing harmonies -> Reverb tail dissolve & pedal bloom...")
    for n in activeNotes {
        sendNoteOff(n)
    }

    // Bloom reverb during tail
    for step in 0..<25 {
        let rev = Float(0.90 + 0.08 * (Double(step) / 25.0))
        setParam("Macro 3", rev)
        Thread.sleep(forTimeInterval: 0.15)
    }
    
    for n in pedalDrone {
        sendNoteOff(n)
    }
    Thread.sleep(forTimeInterval: 3.5)

    print("✅ Ambient Drone Soundscape complete.\n")
    sema.signal()
}

sema.wait()

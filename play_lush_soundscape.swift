// Compatibility entry point for the current offline audition workflow.
// The former standalone supersaw patch is obsolete. This delegates to the
// shared preview tools instead of maintaining a second sound design.
// Run from the repository root: swift play_lush_soundscape.swift
// Produces assets/Soundscape-preview.wav; does not play through speakers.
// See docs/SOUND_DESIGN_WORKFLOW.md. The old bin/play_lush_soundscape binary
// is historical and is not updated by tools/build.sh.
import Foundation

func run(_ arguments: [String]) throws {
    let process = Process()
    process.executableURL = URL(fileURLWithPath: "/usr/bin/env")
    process.arguments = arguments
    try process.run()
    process.waitUntilExit()
    if process.terminationStatus != 0 { exit(process.terminationStatus) }
}

do {
    try run(["python3", "tools/preview_plan.py"])
    try run(["swift", "-module-cache-path", "/tmp/soundscape-swift-cache", "tools/render_preview.swift"])
} catch {
    fputs("Preview failed: \(error)\n", stderr)
    exit(1)
}

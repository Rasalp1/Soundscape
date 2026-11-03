import Cocoa

public class MenuBarController: NSObject, IPCServerDelegate {
    public static let shared = MenuBarController()
    
    public var statusItem: NSStatusItem!
    private var statusMenuItem: NSMenuItem!
    private var modeMenuItem: NSMenuItem!
    private var muteMenuItem: NSMenuItem!
    private var openGUIMenuItem: NSMenuItem!
    
    private var isBlendedMode: Bool = true
    private var currentTension: Float = 0.0
    private var currentState: String = "Idle"
    private var currentMode: String = "Lydian"
    private var currentAgent: String = "No Agent"
    
    public override init() {
        super.init()
        setupStatusItem()
        IPCServer.shared.delegate = self
    }
    
    private func setupStatusItem() {
        // Create compact, icon-only status item on the system status bar
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        statusItem.isVisible = true
        statusItem.autosaveName = "SoundscapeMenuBarItem"
        
        setIcon(name: "waveform")
        statusItem.button?.toolTip = "Soundscape (Serum 2 Engine)"
        
        let menu = NSMenu()
        
        let headerItem = NSMenuItem(title: "🎵 Soundscape — Serum 2 Host", action: nil, keyEquivalent: "")
        headerItem.isEnabled = false
        menu.addItem(headerItem)
        
        menu.addItem(NSMenuItem.separator())
        
        statusMenuItem = NSMenuItem(title: "Status: Idle | Mode: Lydian (0.00)", action: nil, keyEquivalent: "")
        statusMenuItem.isEnabled = false
        menu.addItem(statusMenuItem)
        
        for (layer, name) in ["Aurora · Pad", "Prism · Plucks", "Root · Bass"].enumerated() {
            let item = NSMenuItem(title: "Open \(name)…", action: #selector(openGUIAction(_:)), keyEquivalent: "")
            item.tag = layer
            item.target = self
            menu.addItem(item)
        }

        let testChordItem = NSMenuItem(title: "Play Lush Test Chord", action: #selector(playTestChordAction), keyEquivalent: "t")
        testChordItem.target = self
        menu.addItem(testChordItem)
        
        menu.addItem(NSMenuItem.separator())
        
        modeMenuItem = NSMenuItem(title: "Mode: Blended Symphony", action: #selector(toggleModeAction), keyEquivalent: "m")
        modeMenuItem.target = self
        menu.addItem(modeMenuItem)
        
        muteMenuItem = NSMenuItem(title: "Mute Audio", action: #selector(toggleMuteAction), keyEquivalent: "")
        muteMenuItem.target = self
        menu.addItem(muteMenuItem)
        
        menu.addItem(NSMenuItem.separator())
        
        let quitItem = NSMenuItem(title: "Quit Soundscape", action: #selector(quitAction), keyEquivalent: "q")
        quitItem.target = self
        menu.addItem(quitItem)
        
        statusItem.menu = menu
        print("✅ Status item attached to NSStatusBar.system as compact waveform icon.")
    }
    
    private func setIcon(name: String) {
        guard let button = statusItem.button else { return }
        let config = NSImage.SymbolConfiguration(pointSize: 15, weight: .medium)
        if let img = NSImage(systemSymbolName: name, accessibilityDescription: "Soundscape")?.withSymbolConfiguration(config) {
            img.isTemplate = true
            button.image = img
        }
        button.title = ""
    }
    
    @objc private func playTestChordAction() {
        print("🎵 Playing test chord from Menu Bar...")
        let chord: [UInt8] = [60, 64, 67, 71] // Cmaj7
        for n in chord {
            AudioEngineManager.shared.noteOn(note: n, velocity: 90)
        }
        DispatchQueue.global().asyncAfter(deadline: .now() + 1.2) {
            for n in chord {
                AudioEngineManager.shared.noteOff(note: n)
            }
        }
    }
    
    @objc private func openGUIAction(_ sender: NSMenuItem) {
        AudioEngineManager.shared.showPluginWindow(layer: sender.tag)
    }
    
    @objc private func toggleModeAction() {
        isBlendedMode.toggle()
        modeMenuItem.title = isBlendedMode ? "Mode: Blended Symphony" : "Mode: Focus Active Agent"
        print("Switched mode to: \(modeMenuItem.title)")
    }
    
    @objc private func toggleMuteAction() {
        let isMuted = !AudioEngineManager.shared.isCurrentlyMuted()
        AudioEngineManager.shared.setMuted(isMuted)
        muteMenuItem.title = isMuted ? "Unmute Audio" : "Mute Audio"
        updateTitle()
    }
    
    private func setMenuBarQuitMarker() {
        let now = Date().timeIntervalSince1970
        let payload = "{\"timestamp\": \(now), \"reason\": \"menubar_quit\"}\n"
        let home = FileManager.default.homeDirectoryForCurrentUser
        let dir = home.appendingPathComponent(".config/soundscape")
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let marker = dir.appendingPathComponent("menubar_quit")
        try? payload.write(to: marker, atomically: true, encoding: .utf8)
        let tmpMarker = URL(fileURLWithPath: "/tmp/soundscape_menubar_quit")
        try? payload.write(to: tmpMarker, atomically: true, encoding: .utf8)
        print("🛑 Menu bar quit marker set (timestamp: \(now))")
    }

    @objc public func quitAction() {
        setMenuBarQuitMarker()
        IPCServer.shared.broadcast(event: ["event": "menubar_quit", "timestamp": Date().timeIntervalSince1970])
        usleep(50_000)
        AudioEngineManager.shared.stop()
        IPCServer.shared.stop()
        NSApp.terminate(nil)
    }
    
    public func ipcServerDidUpdateStatus(tension: Float, state: String, agentName: String, mode: String) {
        self.currentTension = tension
        self.currentState = state
        self.currentAgent = agentName
        self.currentMode = mode
        
        statusMenuItem.title = "Status: \(state) (\(agentName)) | \(mode) [Tension: \(String(format: "%.2f", tension))]"
        updateTitle()
    }
    
    private func updateTitle() {
        guard let button = statusItem.button else { return }
        if AudioEngineManager.shared.isCurrentlyMuted() {
            setIcon(name: "speaker.slash")
            button.toolTip = "Soundscape [Muted]"
        } else {
            setIcon(name: "waveform")
            button.toolTip = "Soundscape: \(currentMode) | Tension: \(String(format: "%.2f", currentTension))"
        }
    }
}

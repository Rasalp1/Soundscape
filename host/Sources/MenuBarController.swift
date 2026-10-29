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
        // Create status item on the system status bar
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        statusItem.isVisible = true
        
        if let button = statusItem.button {
            // Use native SF Symbol for guaranteed visibility on macOS
            if let image = NSImage(systemSymbolName: "waveform", accessibilityDescription: "Soundscape") {
                image.isTemplate = true
                button.image = image
                button.imagePosition = .imageLeading
            }
            button.title = " 🌿"
            button.toolTip = "Soundscape — Serum 2 Engine"
        }
        
        let menu = NSMenu()
        
        let headerItem = NSMenuItem(title: "Soundscape — Serum 2 Host", action: nil, keyEquivalent: "")
        headerItem.isEnabled = false
        menu.addItem(headerItem)
        
        menu.addItem(NSMenuItem.separator())
        
        statusMenuItem = NSMenuItem(title: "Status: Idle | Key: Lydian (0.0)", action: nil, keyEquivalent: "")
        statusMenuItem.isEnabled = false
        menu.addItem(statusMenuItem)
        
        openGUIMenuItem = NSMenuItem(title: "Open Serum 2 Interface...", action: #selector(openGUIAction), keyEquivalent: "s")
        openGUIMenuItem.target = self
        menu.addItem(openGUIMenuItem)
        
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
        print("✅ Status item attached to NSStatusBar.system successfully.")
    }
    
    @objc private func openGUIAction() {
        AudioEngineManager.shared.showPluginWindow()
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
    
    @objc private func quitAction() {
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
        if let button = statusItem.button {
            if AudioEngineManager.shared.isCurrentlyMuted() {
                button.title = " 🔇"
                return
            }
            let icon: String
            if currentTension < 0.3 {
                icon = "🌿"
            } else if currentTension < 0.7 {
                icon = "⚡"
            } else {
                icon = "🔥"
            }
            button.title = " \(icon) \(String(format: "%.2f", currentTension))"
        }
    }
}

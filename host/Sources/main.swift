import Cocoa

public var globalAppDelegate: AppDelegate?

public class AppDelegate: NSObject, NSApplicationDelegate {
    public func applicationDidFinishLaunching(_ notification: Notification) {
        let home = FileManager.default.homeDirectoryForCurrentUser
        let marker = home.appendingPathComponent(".config/soundscape/menubar_quit")
        try? FileManager.default.removeItem(at: marker)
        try? FileManager.default.removeItem(atPath: "/tmp/soundscape_menubar_quit")

        print("Starting Soundscape Host...")
        
        AudioEngineManager.shared.start { success, message in
            if success {
                print("✅ \(message)")
                IPCServer.shared.start()
            } else {
                print("❌ \(message)")
            }
        }
        
        _ = MenuBarController.shared
        print("✅ Soundscape Host is running in macOS Menu Bar.")
    }
    
    public func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        AudioEngineManager.shared.showPluginWindow()
        return true
    }
    
    public func applicationWillTerminate(_ notification: Notification) {
        AudioEngineManager.shared.stop()
        IPCServer.shared.stop()
    }
}

let app = NSApplication.shared
signal(SIGPIPE, SIG_IGN)
globalAppDelegate = AppDelegate()
app.delegate = globalAppDelegate
app.setActivationPolicy(.accessory)
app.run()

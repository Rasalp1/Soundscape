import Foundation

public protocol IPCServerDelegate: AnyObject {
    func ipcServerDidUpdateStatus(tension: Float, state: String, agentName: String, mode: String)
}

public class IPCServer {
    public static let shared = IPCServer()
    public weak var delegate: IPCServerDelegate?
    
    private let socketDir: URL
    private let socketPath: String
    private let ipcQueue = DispatchQueue(label: "com.soundscape.ipc", qos: .userInteractive)
    private var serverSource: DispatchSourceRead?
    private var serverSocket: Int32 = -1
    private var clientSources: [Int32: DispatchSourceRead] = [:]
    private var clientBuffers: [Int32: Data] = [:]

    private init() {
        let dir = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent(".config/soundscape")
        self.socketDir = dir
        self.socketPath = dir.appendingPathComponent("soundscape.sock").path
    }
    
    public func start() {
        try? FileManager.default.createDirectory(at: socketDir, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
        unlink(socketPath)
        
        serverSocket = socket(AF_UNIX, SOCK_STREAM, 0)
        guard serverSocket >= 0 else {
            print("❌ Failed to create Unix domain socket: \(errno)")
            return
        }
        
        var addr = sockaddr_un()
        addr.sun_family = sa_family_t(AF_UNIX)
        
        let pathLen = MemoryLayout.size(ofValue: addr.sun_path)
        withUnsafeMutablePointer(to: &addr.sun_path) { ptr in
            ptr.withMemoryRebound(to: CChar.self, capacity: pathLen) { dest in
                _ = socketPath.withCString { src in
                    strncpy(dest, src, pathLen - 1)
                }
            }
        }
        
        var bindAddr = addr
        let bindResult = withUnsafePointer(to: &bindAddr) { ptr in
            ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) { sa in
                bind(serverSocket, sa, socklen_t(MemoryLayout<sockaddr_un>.size))
            }
        }
        
        guard bindResult == 0 else {
            print("❌ Failed to bind Unix domain socket to \(socketPath): \(errno)")
            close(serverSocket)
            return
        }
        
        chmod(socketPath, 0o600)
        
        guard listen(serverSocket, 10) == 0 else {
            print("❌ Failed to listen on socket: \(errno)")
            close(serverSocket)
            return
        }
        
        let flags = fcntl(serverSocket, F_GETFL, 0)
        _ = fcntl(serverSocket, F_SETFL, flags | O_NONBLOCK)
        
        let source = DispatchSource.makeReadSource(fileDescriptor: serverSocket, queue: ipcQueue)
        source.setEventHandler { [weak self] in
            self?.acceptClients()
        }
        source.setCancelHandler { [weak self] in
            if let fd = self?.serverSocket, fd >= 0 {
                close(fd)
            }
        }
        source.resume()
        self.serverSource = source
        print("✅ Soundscape IPC Server listening on \(socketPath)")
    }
    
    private func acceptClients() {
        var clientAddr = sockaddr_un()
        var addrLen = socklen_t(MemoryLayout<sockaddr_un>.size)
        
        let clientFd = withUnsafeMutablePointer(to: &clientAddr) { ptr in
            ptr.withMemoryRebound(to: sockaddr.self, capacity: 1) { sa in
                accept(serverSocket, sa, &addrLen)
            }
        }
        
        guard clientFd >= 0 else { return }
        
        var opt: Int32 = 1
        setsockopt(clientFd, SOL_SOCKET, SO_NOSIGPIPE, &opt, socklen_t(MemoryLayout<Int32>.size))
        
        let flags = fcntl(clientFd, F_GETFL, 0)
        _ = fcntl(clientFd, F_SETFL, flags | O_NONBLOCK)
        
        clientBuffers[clientFd] = Data()
        
        let clientSource = DispatchSource.makeReadSource(fileDescriptor: clientFd, queue: ipcQueue)
        clientSource.setEventHandler { [weak self] in
            self?.readFromClient(clientFd: clientFd)
        }
        clientSource.setCancelHandler { [weak self] in
            close(clientFd)
            self?.clientBuffers.removeValue(forKey: clientFd)
            self?.clientSources.removeValue(forKey: clientFd)
        }
        clientSource.resume()
        clientSources[clientFd] = clientSource
    }
    
    private func readFromClient(clientFd: Int32) {
        var buffer = [UInt8](repeating: 0, count: 4096)
        let bytesRead = read(clientFd, &buffer, buffer.count)
        
        if bytesRead <= 0 {
            if let src = clientSources[clientFd] {
                src.cancel()
            }
            return
        }
        
        guard var currentData = clientBuffers[clientFd] else { return }
        currentData.append(buffer, count: bytesRead)
        
        let newline = UInt8(ascii: "\n")
        while let newlineIndex = currentData.firstIndex(of: newline) {
            let lineData = currentData.subdata(in: 0..<newlineIndex)
            currentData.removeSubrange(0...newlineIndex)
            handleCommand(data: lineData, clientFd: clientFd)
        }
        clientBuffers[clientFd] = currentData
    }
    
    private func handleCommand(data: Data, clientFd: Int32) {
        guard let json = try? JSONSerialization.jsonObject(with: data, options: []) as? [String: Any],
              let cmd = json["cmd"] as? String else {
            return
        }
        
        let channel = UInt8(clamping: max(0, min(2, json["channel"] as? Int ?? 0)))
        
        switch cmd {
        case "set_param":
            if let name = json["name"] as? String, let val = json["value"] as? Double {
                let ok = AudioEngineManager.shared.setParameter(name: name, value: Float(val), layer: Int(channel))
                if json["reply"] as? Bool == true {
                    let object: [String: Any] = ["name": name, "value": ok ? 1 : 0]
                    let reply = String(data: try! JSONSerialization.data(withJSONObject: object), encoding: .utf8)! + "\n"
                    reply.withCString { _ = write(clientFd, $0, strlen($0)) }
                }
            }
        case "load_state":
            if let path = json["path"] as? String {
                let ok = AudioEngineManager.shared.loadState(path: path, layer: Int(channel))
                let reply = "{\"name\":\"load_state\",\"value\":\(ok ? 1 : 0)}\n"
                reply.withCString { _ = write(clientFd, $0, strlen($0)) }
            }
        case "set_fx":
            let rev = Float(json["reverb"] as? Double ?? 0.5)
            let del = Float(json["delay"] as? Double ?? 0.3)
            AudioEngineManager.shared.setFX(reverbMix: rev, delayMix: del)
        case "get_param":
            if let name = json["name"] as? String {
                if let val = AudioEngineManager.shared.getParameter(name: name, layer: Int(channel)) {
                    let reply = "{\"status\": \"ok\", \"name\": \"\(name)\", \"value\": \(val)}\n"
                    reply.withCString { _ = write(clientFd, $0, strlen($0)) }
                } else {
                    let reply = "{\"status\": \"not_found\", \"name\": \"\(name)\"}\n"
                    reply.withCString { _ = write(clientFd, $0, strlen($0)) }
                }
            }
        case "note_on":
            if let note = json["note"] as? Int, let velocity = json["velocity"] as? Int {
                AudioEngineManager.shared.noteOn(note: UInt8(clamping: max(0, min(127, note))), velocity: UInt8(clamping: max(0, min(127, velocity))), channel: channel)
            }
        case "note_off":
            if let note = json["note"] as? Int {
                let vel = UInt8(clamping: max(0, min(127, json["velocity"] as? Int ?? 0)))
                AudioEngineManager.shared.noteOff(note: UInt8(clamping: max(0, min(127, note))), velocity: vel, channel: channel)
            }
        case "cc":
            if let controller = json["controller"] as? Int, let value = json["value"] as? Int {
                AudioEngineManager.shared.controlChange(controller: UInt8(clamping: max(0, min(127, controller))), value: UInt8(clamping: max(0, min(127, value))), channel: channel)
            }
        case "macro":
            if let index = json["index"] as? Int, let value = json["value"] as? Double {
                AudioEngineManager.shared.setMacro(index: index, normalizedValue: Float(value), channel: channel)
            }
        case "all_off":
            AudioEngineManager.shared.allNotesOff(channel: channel)
        case "mute":
            if let muted = json["muted"] as? Bool {
                AudioEngineManager.shared.setMuted(muted)
            }
        case "set_volume":
            if let vol = json["volume"] as? Double {
                AudioEngineManager.shared.setVolume(Float(vol))
            }
        case "open_gui":
            AudioEngineManager.shared.showPluginWindow(layer: Int(channel))
        case "status":
            let tension = Float(json["tension"] as? Double ?? 0.0)
            let state = json["state"] as? String ?? "idle"
            let agentName = json["agent_name"] as? String ?? "Agent"
            let mode = json["mode"] as? String ?? "Lydian"
            DispatchQueue.main.async { [weak self] in
                self?.delegate?.ipcServerDidUpdateStatus(tension: tension, state: state, agentName: agentName, mode: mode)
            }
        case "inspect":
            DispatchQueue.main.async {
                let object: [String: Any] = ["name": "inspect", "value": [
                    "instances": AudioEngineManager.shared.instanceInfo(),
                    "muted": AudioEngineManager.shared.isCurrentlyMuted()]]
                guard var data = try? JSONSerialization.data(withJSONObject: object) else { return }
                data.append(UInt8(ascii: "\n"))
                self.ipcQueue.async {
                    data.withUnsafeBytes { buffer in
                        if let base = buffer.baseAddress { _ = write(clientFd, base, buffer.count) }
                    }
                }
            }
        case "ping":
            let reply = "{\"status\":\"ok\",\"plugin\":\"Serum 2\",\"protocol\":2,\"name\":\"ping\",\"value\":2}\n"
            reply.withCString { ptr in
                _ = write(clientFd, ptr, strlen(ptr))
            }
        case "quit":
            DispatchQueue.main.async {
                MenuBarController.shared.quitAction()
            }
        default:
            break
        }
    }
    
    public func broadcast(event: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: event, options: []) else { return }
        var lineData = data
        lineData.append(UInt8(ascii: "\n"))
        
        ipcQueue.async { [weak self] in
            guard let self = self else { return }
            for (fd, _) in self.clientSources {
                lineData.withUnsafeBytes { ptr in
                    guard let base = ptr.baseAddress else { return }
                    _ = write(fd, base, lineData.count)
                }
            }
        }
    }
    
    public func stop() {
        ipcQueue.sync { [weak self] in
            guard let self = self else { return }
            for (_, src) in self.clientSources {
                src.cancel()
            }
            self.clientSources.removeAll()
            self.clientBuffers.removeAll()
            self.serverSource?.cancel()
            self.serverSource = nil
            unlink(self.socketPath)
        }
    }
}

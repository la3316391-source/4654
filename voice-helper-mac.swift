import Foundation
import Speech
import AVFoundation
import Darwin

final class VoiceHelper: NSObject, SFSpeechRecognizerDelegate {
    private let recognizer = SFSpeechRecognizer(locale: Locale(identifier: "zh-CN"))
    private let audioEngine = AVAudioEngine()
    private var request: SFSpeechAudioBufferRecognitionRequest?
    private var task: SFSpeechRecognitionTask?
    private var tapInstalled = false
    private var stopped = false

    override init() {
        super.init()
        recognizer?.delegate = self
    }

    private func emit(_ type: String, _ values: [String: Any] = [:]) {
        var object = values
        object["type"] = type
        guard JSONSerialization.isValidJSONObject(object),
              let data = try? JSONSerialization.data(withJSONObject: object),
              let line = String(data: data, encoding: .utf8) else { return }
        print(line)
        fflush(stdout)
    }

    func start() {
        guard !stopped else { return }
        let status = AVCaptureDevice.authorizationStatus(for: .audio)
        if status == .authorized {
            requestSpeechAuthorizationAndStart()
        } else if status == .denied || status == .restricted {
            emit("error", ["message": "未授权麦克风，请在系统设置→隐私与安全性→麦克风中允许鲸鱼娘。"])
        } else {
            AVCaptureDevice.requestAccess(for: .audio) { [weak self] granted in
                guard let self else { return }
                DispatchQueue.main.async {
                    guard granted else {
                        self.emit("error", ["message": "未授权麦克风，请在系统设置→隐私与安全性→麦克风中允许鲸鱼娘。"])
                        return
                    }
                    self.requestSpeechAuthorizationAndStart()
                }
            }
        }
    }

    private func requestSpeechAuthorizationAndStart() {
        SFSpeechRecognizer.requestAuthorization { [weak self] status in
            guard let self else { return }
            DispatchQueue.main.async {
                guard status == .authorized else {
                    self.emit("error", ["message": "未授权语音识别，请在系统设置→隐私与安全性→语音识别中允许鲸鱼娘。"])
                    return
                }
                self.beginRecognition(resumed: false)
            }
        }
    }

    private func removeInputTap() {
        guard tapInstalled else { return }
        audioEngine.inputNode.removeTap(onBus: 0)
        tapInstalled = false
    }

    private func beginRecognition(resumed: Bool) {
        guard let recognizer, recognizer.isAvailable else {
            emit("error", ["message": "macOS 语音识别服务当前不可用。"])
            return
        }

        let input = audioEngine.inputNode
        audioEngine.stop()
        removeInputTap()
        task?.cancel()
        task = nil
        request?.endAudio()
        request = SFSpeechAudioBufferRecognitionRequest()
        guard let request else { return }
        request.shouldReportPartialResults = true

        let format = input.outputFormat(forBus: 0)
        input.installTap(onBus: 0, bufferSize: 1024, format: format) { [weak self] buffer, _ in
            self?.request?.append(buffer)
        }
        tapInstalled = true
        do {
            audioEngine.prepare()
            try audioEngine.start()
        } catch {
            removeInputTap()
            audioEngine.stop()
            emit("error", ["message": "音频引擎启动失败：\(error.localizedDescription)"])
            return
        }

        task = recognizer.recognitionTask(with: request) { [weak self] result, error in
            guard let self else { return }
            if let result {
                let text = result.bestTranscription.formattedString
                self.emit(result.isFinal ? "final" : "partial", ["text": text])
            }
            if let error, !self.stopped {
                self.emit("error", ["message": error.localizedDescription])
            }
        }
        emit(resumed ? "resumed" : "ready")
    }

    func command(_ value: String) {
        switch value.trimmingCharacters(in: .whitespacesAndNewlines).lowercased() {
        case "pause":
            audioEngine.pause()
            removeInputTap()
            request?.endAudio()
            emit("paused")
        case "resume":
            beginRecognition(resumed: true)
        case "stop":
            stopped = true
            audioEngine.stop()
            removeInputTap()
            request?.endAudio()
            task?.cancel()
            task = nil
            request = nil
            emit("exit", ["code": 0])
            exit(0)
        default:
            break
        }
    }
}

let helper = VoiceHelper()
DispatchQueue.global(qos: .userInitiated).async {
    while let line = readLine() {
        DispatchQueue.main.async { helper.command(line) }
    }
}
helper.start()
RunLoop.main.run()

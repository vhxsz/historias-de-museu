// Camera lenta com quadros criados pelo macOS (VideoToolbox), sem baixar modelo e sem tremido de quadro repetido.
// uso: lenta entrada.mov saida.mov primeiro_quadro quantos_quadros velocidade      (velocidade 0.8 = 80% do normal)
import AVFoundation
import CoreVideo
import Foundation
import VideoToolbox

let a = CommandLine.arguments
guard a.count == 6, let k0 = Int(a[3]), let n = Int(a[4]), let vel = Double(a[5]) else { print("uso: lenta entrada saida primeiro_quadro quantos velocidade"); exit(2) }
let sem = DispatchSemaphore(value: 0)
var codigo: Int32 = 1
Task {
  do {
    let asset = AVURLAsset(url: URL(fileURLWithPath: a[1])), saida = URL(fileURLWithPath: a[2])
    try? FileManager.default.removeItem(at: saida)
    let track = try await asset.loadTracks(withMediaType: .video)[0]
    let size = try await track.load(.naturalSize), fps = try await track.load(.nominalFrameRate)
    let w = Int(size.width), h = Int(size.height)
    guard VTFrameRateConversionConfiguration.isSupported, let cfg = VTFrameRateConversionConfiguration(frameWidth: w, frameHeight: h, usePrecomputedFlow: false, qualityPrioritization: .quality, revision: VTFrameRateConversionConfiguration.defaultRevision) else { print("sem suporte para \(w)x\(h)"); exit(3) }
    let proc = VTFrameProcessor(); try proc.startSession(configuration: cfg)
    var sa = cfg.sourcePixelBufferAttributes as [String: Any]; sa[kCVPixelBufferWidthKey as String] = w; sa[kCVPixelBufferHeightKey as String] = h
    let reader = try AVAssetReader(asset: asset); let rout = AVAssetReaderTrackOutput(track: track, outputSettings: sa); rout.alwaysCopiesSampleData = true
    reader.timeRange = CMTimeRange(start: CMTime(seconds: max(0, (Double(k0) - 0.5) / Double(fps)), preferredTimescale: 24000), duration: CMTime(seconds: (Double(n) * vel + 3) / Double(fps), preferredTimescale: 24000))
    reader.add(rout); reader.startReading(); var q: [CVPixelBuffer] = []
    while let sb = rout.copyNextSampleBuffer() { if let pb = CMSampleBufferGetImageBuffer(sb) { q.append(pb) } }
    guard q.count > 1 else { print("sem quadros"); exit(4) }
    let writer = try AVAssetWriter(outputURL: saida, fileType: .mov)
    let winp = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.proRes422HQ, AVVideoWidthKey: w, AVVideoHeightKey: h]); winp.expectsMediaDataInRealTime = false
    let ad = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: winp, sourcePixelBufferAttributes: nil); writer.add(winp); writer.startWriting(); writer.startSession(atSourceTime: .zero)
    var da = cfg.destinationPixelBufferAttributes as [String: Any]; da[kCVPixelBufferWidthKey as String] = w; da[kCVPixelBufferHeightKey as String] = h; da[kCVPixelBufferIOSurfacePropertiesKey as String] = [String: Any]()
    var pool: CVPixelBufferPool?; CVPixelBufferPoolCreate(nil, nil, da as CFDictionary, &pool)
    let tempo = { (k: Double) in CMTime(value: CMTimeValue(k * 1000), timescale: CMTimeScale(fps * 1000)) }
    var novos = 0
    for i in 0..<n {
      let pos = min(Double(i) * vel, Double(q.count - 1)), k = Int(pos), f = pos - Double(k); var quadro = q[f > 0.96 ? min(k + 1, q.count - 1) : k]
      if f > 0.04, f <= 0.96, k + 1 < q.count {
        var o: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, pool!, &o)
        let p = VTFrameRateConversionParameters(sourceFrame: VTFrameProcessorFrame(buffer: q[k], presentationTimeStamp: tempo(Double(k)))!, nextFrame: VTFrameProcessorFrame(buffer: q[k + 1], presentationTimeStamp: tempo(Double(k + 1)))!, opticalFlow: nil, interpolationPhase: [Float(f)], submissionMode: .random, destinationFrames: [VTFrameProcessorFrame(buffer: o!, presentationTimeStamp: tempo(pos))!])!
        try await proc.process(parameters: p); CVBufferPropagateAttachments(q[k], o!); quadro = o!; novos += 1
      }
      while !winp.isReadyForMoreMediaData { try await Task.sleep(nanoseconds: 2_000_000) }
      ad.append(quadro, withPresentationTime: tempo(Double(i)))
    }
    winp.markAsFinished(); await writer.finishWriting(); proc.endSession(); codigo = writer.status == .completed ? 0 : 5
    print("ok \(n) quadros, \(novos) criados, \(w)x\(h)")
  } catch { print("ERRO", error) }
  sem.signal()
}
sem.wait()
exit(codigo)

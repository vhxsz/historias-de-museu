// acha os rostos em instantes de um vídeo, com o Vision do macOS (nada sai do Mac)
// uso: rostos video.mp4 1.20 3.45 ...   ->  uma linha JSON por instante: {"t":1.2,"rostos":[[x,y,w,h],...]} em pixels do vídeo
import AVFoundation
import Foundation
import Vision

let a = CommandLine.arguments
guard a.count > 2 else { FileHandle.standardError.write("uso: rostos video.mp4 t1 t2 ...\n".data(using: .utf8)!); exit(2) }
let g = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: a[1])))
g.appliesPreferredTrackTransform = true
g.requestedTimeToleranceBefore = .zero
g.requestedTimeToleranceAfter = .zero
for s in a.dropFirst(2) {
    guard let t = Double(s), let q = try? g.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 24000), actualTime: nil) else { continue }
    let r = VNDetectFaceRectanglesRequest()
    try? VNImageRequestHandler(cgImage: q, options: [:]).perform([r])
    let (w, h) = (Double(q.width), Double(q.height))
    let c = (r.results ?? []).filter { $0.confidence > 0.5 }.map { f -> String in
        let b = f.boundingBox
        return "[\(Int(b.minX * w)),\(Int((1 - b.maxY) * h)),\(Int(b.width * w)),\(Int(b.height * h))]"
    }
    print("{\"t\":\(t),\"rostos\":[\(c.joined(separator: ","))]}")
}

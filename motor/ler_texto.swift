// lê o texto que aparece em cada imagem (Vision, no próprio Mac). uso: ler_texto a.png b.png → uma linha por imagem, trechos separados por " | "
import Foundation
import Vision
import ImageIO
for a in CommandLine.arguments.dropFirst() {
    guard let s = CGImageSourceCreateWithURL(URL(fileURLWithPath: a) as CFURL, nil), let im = CGImageSourceCreateImageAtIndex(s, 0, nil) else { print(""); continue }
    let r = VNRecognizeTextRequest(); r.recognitionLevel = .accurate; r.recognitionLanguages = ["pt-BR"]; r.usesLanguageCorrection = false; r.minimumTextHeight = 0.008
    try? VNImageRequestHandler(cgImage: im).perform([r])
    print((r.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: " | "))
}

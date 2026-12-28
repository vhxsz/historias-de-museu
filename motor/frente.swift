// Separa quem está na frente do fundo, com o Vision do macOS: frente.swift imagem mascara.png [largura]
import AppKit
import CoreImage
import Vision
let a = CommandLine.arguments, url = URL(fileURLWithPath: a[1])
guard let src = CIImage(contentsOf: url) else { print("imagem não abriu"); exit(1) }
let larg = a.count > 3 ? Double(a[3])! : 720, img = src.transformed(by: CGAffineTransform(scaleX: larg / src.extent.width, y: larg / src.extent.width)), ctx = CIContext()
let h = VNImageRequestHandler(ciImage: img), obj = VNGenerateForegroundInstanceMaskRequest(), gente = VNGeneratePersonSegmentationRequest()
gente.qualityLevel = .accurate; gente.outputPixelFormat = kCVPixelFormatType_OneComponent8
do { try h.perform([obj, gente]) } catch { print("erro: \(error)"); exit(1) }
var fim = CIImage(color: .black).cropped(to: img.extent), n = 0
if let r = obj.results?.first, let b = try? r.generateScaledMaskForImage(forInstances: r.allInstances, from: h) { fim = CIImage(cvPixelBuffer: b); n = r.allInstances.count }
if let p = gente.results?.first {
  let c = CIImage(cvPixelBuffer: p.pixelBuffer), m = c.transformed(by: CGAffineTransform(scaleX: img.extent.width / c.extent.width, y: img.extent.height / c.extent.height))
  let f = CIFilter(name: "CIMaximumCompositing")!; f.setValue(m, forKey: kCIInputImageKey); f.setValue(fim, forKey: kCIInputBackgroundImageKey); fim = f.outputImage!.cropped(to: img.extent)
}
let g = ctx.createCGImage(fim, from: img.extent, format: .L8, colorSpace: CGColorSpaceCreateDeviceGray())!
try! NSBitmapImageRep(cgImage: g).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2]))
print("\(n) objetos na frente")

import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
if args.count < 2 {
  fputs("usage: vision_ocr <image-path>\n", stderr)
  exit(2)
}

let url = URL(fileURLWithPath: args[1])
guard let image = NSImage(contentsOf: url),
      let tiff = image.tiffRepresentation,
      let rep = NSBitmapImageRep(data: tiff),
      let cg = rep.cgImage else {
  fputs("cannot open image\n", stderr)
  exit(1)
}

let request = VNRecognizeTextRequest { req, err in
  if let err = err {
    fputs("ocr error: \(err)\n", stderr)
    exit(1)
  }
  var output: [[String: Any]] = []
  for obs in (req.results as? [VNRecognizedTextObservation] ?? []) {
    guard let candidate = obs.topCandidates(1).first else { continue }
    let box = obs.boundingBox
    output.append([
      "text": candidate.string,
      "confidence": candidate.confidence,
      "x": box.origin.x,
      "y": box.origin.y,
      "w": box.size.width,
      "h": box.size.height,
    ])
  }
  do {
    let data = try JSONSerialization.data(withJSONObject: output, options: [.prettyPrinted])
    FileHandle.standardOutput.write(data)
  } catch {
    fputs("json error: \(error)\n", stderr)
    exit(1)
  }
}

request.recognitionLevel = .accurate
request.usesLanguageCorrection = true

do {
  try VNImageRequestHandler(cgImage: cg, options: [:]).perform([request])
} catch {
  fputs("perform error: \(error)\n", stderr)
  exit(1)
}

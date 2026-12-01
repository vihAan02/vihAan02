// Rasterizes one line of text in a given font file (TTF/OTF/WOFF) to an 8-bit coverage bitmap, centred
// horizontally with its baseline at y. Output: raw W*H bytes (row 0 = top), 255 = inside the glyphs.
// Build:  swiftc -O tools/video2ascii/raster_text.swift -o tools/video2ascii/raster_text
// Usage:  raster_text <font file> <text> <size px> <W> <H> <baseline y> <out.raw>
import CoreGraphics
import CoreText
import Foundation

let a = CommandLine.arguments
guard a.count == 8 else { print("usage: raster_text <font> <text> <size> <W> <H> <baseline> <out.raw>"); exit(1) }
let data = try! Data(contentsOf: URL(fileURLWithPath: a[1])) as CFData
guard let desc = CTFontManagerCreateFontDescriptorFromData(data) else { print("could not load font"); exit(1) }
let size = CGFloat(Double(a[3])!), W = Int(a[4])!, H = Int(a[5])!, base = CGFloat(Double(a[6])!)
let font = CTFontCreateWithFontDescriptor(desc, size, nil)
let str = NSAttributedString(string: a[2], attributes: [NSAttributedString.Key(kCTFontAttributeName as String): font,
    NSAttributedString.Key(kCTForegroundColorFromContextAttributeName as String): true])
let line = CTLineCreateWithAttributedString(str)
let width = CTLineGetTypographicBounds(line, nil, nil, nil)

var px = [UInt8](repeating: 0, count: W * H)
px.withUnsafeMutableBytes { p in
    let ctx = CGContext(data: p.baseAddress, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W,
                        space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue)!
    ctx.setFillColor(gray: 1, alpha: 1)
    ctx.textPosition = CGPoint(x: (CGFloat(W) - CGFloat(width)) / 2, y: CGFloat(H) - base)  // CG origin is bottom-left
    CTLineDraw(line, ctx)
}
try! Data(px).write(to: URL(fileURLWithPath: a[7]))
print(String(format: "rendered '%@' at %.0fpx, %.1fpx wide", a[2], Double(size), width))

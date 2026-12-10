// Prints a PDF's page count on line 1, then its text.
import PDFKit
let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
print(doc.pageCount)
for i in 0..<doc.pageCount { print(doc.page(at: i)?.string ?? "") }

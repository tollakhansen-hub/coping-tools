import Foundation
import WebKit
#if os(iOS)
import UIKit
#else
import AppKit
#endif

let tests: [(String, String?)] = [
    ("body-wont-settle/", "[data-guide-print]"),
    ("mind-wont-stop/", "[data-guide-print]"),
    ("practical-support/", ".care-print-section"),
    ("practical-support/", "#care-print"),
    ("share/", nil),
]
let outputRows = ["body", "mind", "care-section", "care-all", "share"]

#if os(iOS)
final class SheetRenderer: UIPrintPageRenderer {
    let sheet: CGRect
    init(width: CGFloat, height: CGFloat) {
        sheet = CGRect(x: 0, y: 0, width: width, height: height)
        super.init()
    }
    override var paperRect: CGRect { sheet }
    override var printableRect: CGRect { sheet.insetBy(dx: 40, dy: 40) }
}
#endif

@MainActor
final class Probe: NSObject, WKNavigationDelegate {
    let web = WKWebView(frame: .zero)
    var pending: CheckedContinuation<Void, Error>?
    let output: URL
    init(output: URL) {
        self.output = output
        super.init()
        web.navigationDelegate = self
    }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        pending?.resume()
        pending = nil
    }
    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        pending?.resume(throwing: error)
        pending = nil
    }
    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        pending?.resume(throwing: error)
        pending = nil
    }
    func load(_ path: String) async throws {
        try await withCheckedThrowingContinuation { continuation in
            pending = continuation
            let url = URL(string: "https://coping.tools/" + path)!
            web.load(URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 20))
        }
        _ = try await web.callAsyncJavaScript("await document.fonts.ready; return document.title;", arguments: [:], in: nil, contentWorld: .page)
    }
    func prepare(_ selector: String?) async throws -> String {
        let result = try await web.callAsyncJavaScript("""
            window.recordResourceAction = () => {};
            let called = false;
            window.print = () => { called = true; };
            if (selector) {
              const button = document.querySelector(selector);
              if (!button) return 'missing';
              const disclosure = button.closest('details');
              if (disclosure) disclosure.open = true;
              button.click();
              return called ? 'print-called' : 'print-not-called';
            }
            return 'browser-print';
            """, arguments: ["selector": selector as Any? ?? NSNull()], in: nil, contentWorld: .page)
        return result as? String ?? "unknown"
    }
    func saveGuide(_ name: String) async throws {
        let result = try await web.callAsyncJavaScript("""
            const orig = URL.createObjectURL;
            let pdf;
            URL.createObjectURL = blob => { pdf = blob; return orig.call(URL, blob); };
            const click = HTMLAnchorElement.prototype.click;
            HTMLAnchorElement.prototype.click = function () {};
            try {
              window.recordResourceAction = () => {};
              document.querySelector('[data-guide-save]').click();
            } finally {
              URL.createObjectURL = orig;
              HTMLAnchorElement.prototype.click = click;
            }
            if (!pdf || pdf.type !== 'application/pdf') return '';
            return await new Promise(resolve => {
              const reader = new FileReader();
              reader.onload = () => resolve(reader.result.split(',')[1]);
              reader.readAsDataURL(pdf);
            });
            """, arguments: [:], in: nil, contentWorld: .page)
        guard let encoded = result as? String, let data = Data(base64Encoded: encoded), data.count > 1000
        else { throw NSError(domain: "Guide PDF missing", code: 1) }
        try data.write(to: output.appendingPathComponent(name + ".pdf"))
    }
    func printPDF(_ name: String, width: CGFloat, height: CGFloat) throws {
        let url = output.appendingPathComponent(name + ".pdf")
        #if os(iOS)
        let renderer = SheetRenderer(width: width, height: height)
        renderer.addPrintFormatter(web.viewPrintFormatter(), startingAtPageAt: 0)
        let pages = renderer.numberOfPages
        guard pages > 0 else { throw NSError(domain: "UIKit print has no pages", code: 1) }
        renderer.prepare(forDrawingPages: NSRange(location: 0, length: pages))
        try UIGraphicsPDFRenderer(bounds: renderer.paperRect).writePDF(to: url) { context in
            for page in 0..<pages {
                context.beginPage()
                renderer.drawPage(at: page, in: renderer.paperRect)
            }
        }
        #else
        let info = NSPrintInfo()
        info.paperSize = NSSize(width: width, height: height)
        info.leftMargin = 40
        info.rightMargin = 40
        info.topMargin = 40
        info.bottomMargin = 40
        info.isHorizontallyCentered = false
        info.isVerticallyCentered = false
        info.jobDisposition = .save
        info.dictionary()[NSPrintInfo.AttributeKey.jobSavingURL] = url
        let operation = web.printOperation(with: info)
        operation.showsPrintPanel = false
        operation.showsProgressPanel = false
        guard operation.run() else { throw NSError(domain: "AppKit print failed", code: 1) }
        #endif
        guard FileManager.default.fileExists(atPath: url.path)
        else { throw NSError(domain: "Print PDF missing", code: 1) }
    }
    func run() async {
        var outcomes = [String]()
        for prefix in ["", "es/"] {
            let lang = prefix.isEmpty ? "en" : "es"
            for (index, (path, control)) in tests.enumerated() {
                let label = lang + "-" + outputRows[index]
                do {
                    try await load(prefix + path)
                    if index < 2 { try await saveGuide(label + "-download") }
                    let prepared = try await prepare(control)
                    guard prepared == (control == nil ? "browser-print" : "print-called")
                    else { throw NSError(domain: prepared, code: 1) }
                    try printPDF(label + "-A4", width: 595.28, height: 841.89)
                    try printPDF(label + "-Letter", width: 612, height: 792)
                    outcomes.append(label + " rendered")
                } catch {
                    outcomes.append(label + " ERROR " + String(describing: error))
                }
            }
        }
        try? outcomes.joined(separator: "\n").write(to: output.appendingPathComponent("outcomes.txt"), atomically: true, encoding: .utf8)
    }
}

#if os(iOS)
@main
final class App: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    var probe: Probe?
    func application(_ application: UIApplication, didFinishLaunchingWithOptions options: [UIApplication.LaunchOptionsKey: Any]? = nil) -> Bool {
        let destination = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
        let probe = Probe(output: destination)
        let controller = UIViewController()
        controller.view = probe.web
        let window = UIWindow(frame: UIScreen.main.bounds)
        window.rootViewController = controller
        window.makeKeyAndVisible()
        self.window = window
        self.probe = probe
        Task { await probe.run() }
        return true
    }
}
#else
@main
struct App {
    @MainActor
    static func main() {
        let app = NSApplication.shared
        app.setActivationPolicy(.regular)
        let probe = Probe(output: URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true))
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1280, height: 900), styleMask: [.titled, .closable], backing: .buffered, defer: false)
        window.contentView = probe.web
        window.makeKeyAndOrderFront(nil)
        Task {
            await probe.run()
            app.stop(nil)
            let event = NSEvent.otherEvent(with: .applicationDefined, location: .zero, modifierFlags: [], timestamp: 0, windowNumber: 0, context: nil, subtype: 0, data1: 0, data2: 0)
            if let event { app.postEvent(event, atStart: true) }
        }
        app.run()
        withExtendedLifetime(window) {}
    }
}
#endif

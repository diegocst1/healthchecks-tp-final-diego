from http.server import BaseHTTPRequestHandler, HTTPServer


class ReceptorWebhook(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/alerts":
            self.send_error(404)
            return

        longitud = int(self.headers["Content-Length"])
        print(self.rfile.read(longitud).decode("utf-8"), flush=True)
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    print("Receptor listo en http://127.0.0.1:9000/alerts", flush=True)
    HTTPServer(("127.0.0.1", 9000), ReceptorWebhook).serve_forever()

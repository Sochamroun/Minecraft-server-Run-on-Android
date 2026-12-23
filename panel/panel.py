import socket
import sys
from http.server import ThreadingHTTPServer

try:
    from . import runtime
    from .http_api import Handler
except ImportError:
    import runtime
    from http_api import Handler


def wifi_ip():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except OSError:
        return "<phone-wifi-ip>"

def main():
    try: runtime.validate_panel_config()
    except ValueError as e:
        print("Panel configuration error: " + str(e), file=sys.stderr)
        return 2
    try: runtime.select(str(runtime.ROOT))
    except Exception as e: runtime.addlog("Choose a valid server folder from the panel: " + str(e))
    print("\n=== Termux Minecraft Web Panel ===")
    print("Local URL: http://127.0.0.1:%s" % runtime.PORT)
    if not runtime.is_loopback_host():
        print("LAN URL: http://%s:%s" % (wifi_ip(), runtime.PORT))
        print("LAN access is password protected; use only on a trusted network.")
    print("Server folders must contain both server.jar and start.sh.")
    print("Stop panel with Ctrl+C.\n")
    try: ThreadingHTTPServer((runtime.HOST,runtime.PORT),Handler).serve_forever()
    except KeyboardInterrupt: print("\nPanel stopped; Minecraft process is not automatically stopped.")
    return 0


if __name__ == "__main__":
    main()

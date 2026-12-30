import asyncio, base64, os, urllib.parse, sys
UPSTREAM_HOST="hatch-egress-proxy"; UPSTREAM_PORT=3128
proxy_url=os.environ.get("HTTPS_PROXY") or ""
u=urllib.parse.urlparse(proxy_url)
auth=base64.b64encode(f"{u.username}:{u.password}".encode()).decode()
async def handle(reader, writer):
    try:
        line=await reader.readline()
        if not line: return
        parts=line.decode().strip().split()
        if len(parts)<2 or parts[0]!="CONNECT":
            writer.write(b"HTTP/1.1 405 Method Not Allowed\r\n\r\n"); await writer.drain(); return
        target=parts[1]
        # consume headers
        while True:
            h=await reader.readline()
            if h in (b"\r\n", b"\n", b""): break
        # connect upstream
        ur, uw = await asyncio.open_connection(UPSTREAM_HOST, UPSTREAM_PORT)
        uw.write(f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\nProxy-Authorization: Basic {auth}\r\nProxy-Connection: keep-alive\r\n\r\n".encode())
        await uw.drain()
        status=await ur.readline()
        # consume upstream headers
        while True:
            h=await ur.readline()
            if h in (b"\r\n", b"\n", b""): break
        if b"200" not in status:
            print("upstream CONNECT failed:", status, flush=True)
            writer.write(b"HTTP/1.1 502 Bad Gateway\r\n\r\n"); await writer.drain(); return
        writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n"); await writer.drain()
        async def relay(src, dst):
            try:
                while True:
                    data=await src.read(8192)
                    if not data: break
                    dst.write(data); await dst.drain()
            except Exception: pass
            finally:
                try: dst.close()
                except Exception: pass
        await asyncio.gather(relay(reader, uw), relay(ur, writer))
    except Exception as e:
        print("proxy error:", e, flush=True)
    finally:
        try: writer.close()
        except Exception: pass
async def main():
    srv=await asyncio.start_server(handle, "127.0.0.1", 8888)
    print("local proxy listening 127.0.0.1:8888", flush=True)
    async with srv:
        await srv.serve_forever()
asyncio.run(main())

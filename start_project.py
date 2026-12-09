"""
E-Commerce Recommendation System — One-Click Project Launcher
Launches FastAPI backend (port 8000) and Next.js frontend (port 3000).
"""
import os
import sys
import time
import shutil
import subprocess
import webbrowser

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")

NODE_FALLBACK = r"C:\Users\Aryan Raj\AppData\Local\OpenAI\Codex\runtimes\cua_node\cfb32733c877621e\bin"

def find_node():
    node_cmd = shutil.which("node")
    if node_cmd:
        return node_cmd
    cand = os.path.join(NODE_FALLBACK, "node.exe")
    if os.path.exists(cand):
        return cand
    return "node"

def main():
    print("=" * 65)
    print("  E-COMMERCE BIG DATA RECOMMENDATION SYSTEM — LAUNCHER")
    print("=" * 65)

    node_bin = find_node()
    python_bin = sys.executable

    # Add Node directory to PATH if needed
    node_dir = os.path.dirname(node_bin)
    if node_dir and node_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = f"{node_dir};{os.environ.get('PATH', '')}"

    print(f"[*] Python: {python_bin}")
    print(f"[*] Node:   {node_bin}")
    print(f"[*] Root:   {ROOT_DIR}\n")

    # Start FastAPI Backend
    print("[1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ...")
    backend_proc = subprocess.Popen(
        [python_bin, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=BACKEND_DIR
    )

    # Start Next.js Frontend
    print("[2/2] Starting Next.js Dashboard on http://localhost:3000 ...")
    frontend_proc = subprocess.Popen(
        [node_bin, os.path.join("node_modules", "next", "dist", "bin", "next"), "start", "-p", "3000"],
        cwd=FRONTEND_DIR
    )

    time.sleep(3)
    print("\n" + "=" * 65)
    print("  ALL SERVICES ARE RUNNING!")
    print("=" * 65)
    print("  Frontend Dashboard:  http://localhost:3000")
    print("  Backend API Docs:    http://127.0.0.1:8000/docs")
    print("  API Health:          http://127.0.0.1:8000/api/v1/system/health")
    print("\n  Default Login Credentials:")
    print("    Email:    admin@bigdata.local")
    print("    Password: Admin@BigData2024")
    print("=" * 65)
    print("  Press Ctrl+C to stop both servers...\n")

    try:
        while True:
            time.sleep(1)
            if backend_proc.poll() is not None:
                print("[!] Backend exited unexpectedly.")
                break
            if frontend_proc.poll() is not None:
                print("[!] Frontend exited unexpectedly.")
                break
    except KeyboardInterrupt:
        print("\n[*] Shutting down services...")
    finally:
        if backend_proc.poll() is None:
            backend_proc.terminate()
        if frontend_proc.poll() is None:
            frontend_proc.terminate()
        print("[*] All services stopped.")

if __name__ == "__main__":
    main()

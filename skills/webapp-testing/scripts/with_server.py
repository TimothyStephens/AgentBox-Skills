#!/usr/bin/env python3
"""
Start one or more servers, wait for them to be ready, run a command, then clean up.

Usage:
    # Single server
    python scripts/with_server.py --server "npm run dev" --port 5173 -- python automation.py
    python scripts/with_server.py --server "npm start" --port 3000 -- python test.py

    # Multiple servers
    python scripts/with_server.py \
      --server "cd backend && python server.py" --port 3000 \
      --server "cd frontend && npm run dev" --port 5173 \
      -- python test.py

Behaviour:
    A port already in use before start is refused (exit 1): readiness would be
    measured against another process. Each server runs through the shell in its
    own process group, with stdin from /dev/null and its output in
    with_server-<port>-*.log in the temp directory ($TMPDIR, else /tmp); the log
    path is printed and the files are left there. A server must stay in the
    foreground: if its shell exits before the port is ready, even with status 0
    (a server that daemonizes), the run fails with the log's last lines, since a
    daemon outside the group could not be stopped. The exit status is the
    command's, or 1 when a server failed to start. At the end, or on SIGTERM,
    SIGHUP or Ctrl-C, each server's whole process group gets SIGTERM, then
    SIGKILL after 5 s.

Modified by agentbox from anthropics/skills (Apache-2.0); THIRD_PARTY.md,
"skills/webapp-testing", lists the changes.
"""

import os
import signal
import subprocess
import socket
import tempfile
import time
import sys
import argparse


def port_open(port):
    try:
        with socket.create_connection(('localhost', port), timeout=1):
            return True
    except OSError:
        return False


def is_server_ready(port, timeout=30, process=None):
    """Wait for server to be ready by polling the port.

    Returns False as soon as `process` exits, whatever its status: a server
    that has left its process group could not be stopped afterwards.
    See docs/decisions.md, "with_server.py refuses daemonizing servers".
    """
    start_time = time.time()
    while time.time() - start_time < timeout:
        if process is not None and process.poll() is not None:
            return False
        if port_open(port):
            return True
        time.sleep(0.5)
    return False


def log_tail(path, lines=20):
    try:
        with open(path, errors='replace') as f:
            return ''.join(f.readlines()[-lines:])
    except OSError:
        return ''


def group_alive(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def stop(process, grace=5):
    """Stop the server's whole process group: with shell=True the shell's
    children (the real server behind `cd x && npm run dev`) would otherwise
    outlive it. SIGTERM first, SIGKILL whatever is left after `grace` seconds."""
    pgid = process.pid
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    deadline = time.time() + grace
    while time.time() < deadline:
        process.poll()
        if not group_alive(pgid):
            break
        time.sleep(0.1)
    else:
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait()


def exit_on_signal(signum, frame):
    """Turn SIGTERM/SIGHUP into SystemExit, so main's cleanup runs."""
    sys.exit(128 + signum)


def main():
    parser = argparse.ArgumentParser(
        description='Run command with one or more servers',
        epilog='A port already in use is refused. Each server runs in its own process group with '
               'stdin from /dev/null and output logged to with_server-<port>-*.log in $TMPDIR (left '
               'there). A server must stay in the foreground: one whose shell exits before its port '
               'is ready fails the run. The whole group is stopped at the end, or on SIGTERM, '
               'SIGHUP or Ctrl-C.')
    parser.add_argument('--server', action='append', dest='servers', required=True, help='Server command (can be repeated)')
    parser.add_argument('--port', action='append', dest='ports', type=int, required=True, help='Port for each server (must match --server count)')
    parser.add_argument('--timeout', type=int, default=30, help='Timeout in seconds per server (default: 30)')
    parser.add_argument('command', nargs=argparse.REMAINDER, help='Command to run after server(s) ready')

    args = parser.parse_args()

    # Remove the '--' separator if present
    if args.command and args.command[0] == '--':
        args.command = args.command[1:]

    if not args.command:
        print("Error: No command specified to run")
        sys.exit(1)

    # Parse server configurations
    if len(args.servers) != len(args.ports):
        print("Error: Number of --server and --port arguments must match")
        sys.exit(1)

    servers = []
    for cmd, port in zip(args.servers, args.ports):
        servers.append({'cmd': cmd, 'port': port})

    for server in servers:
        if port_open(server['port']):
            print(f"Error: port {server['port']} is already in use; "
                  "readiness would be measured against another process")
            sys.exit(1)

    server_processes = []
    signal.signal(signal.SIGTERM, exit_on_signal)
    signal.signal(signal.SIGHUP, exit_on_signal)

    try:
        # Start all servers
        for i, server in enumerate(servers):
            print(f"Starting server {i+1}/{len(servers)}: {server['cmd']}")

            # Output goes to a log file: a pipe nobody reads fills up and blocks
            # the server, and its crash text would be lost.
            fd, log_path = tempfile.mkstemp(prefix=f'with_server-{server["port"]}-', suffix='.log')
            print(f"Server output: {log_path}")
            # Use shell=True to support commands with cd and &&; a new session
            # makes the shell and everything it starts one process group.
            with os.fdopen(fd, 'wb') as log:
                process = subprocess.Popen(
                    server['cmd'],
                    shell=True,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
            server_processes.append(process)

            # Wait for this server to be ready
            print(f"Waiting for server on port {server['port']}...")
            if not is_server_ready(server['port'], timeout=args.timeout, process=process):
                if process.poll() is not None:
                    why = (f"Server exited with status {process.returncode} before port {server['port']} was ready"
                           " (a server must stay in the foreground; one that daemonizes cannot be stopped)")
                else:
                    why = f"Server failed to start on port {server['port']} within {args.timeout}s"
                print(f"{why}. Last lines of {log_path}:\n{log_tail(log_path)}", file=sys.stderr)
                raise RuntimeError(why)

            print(f"Server ready on port {server['port']}")

        print(f"\nAll {len(servers)} server(s) ready")

        # Run the command
        print(f"Running: {' '.join(args.command)}\n")
        result = subprocess.run(args.command)
        sys.exit(result.returncode)

    finally:
        # A second signal must not cut the cleanup short.
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        # Clean up all servers
        print(f"\nStopping {len(server_processes)} server(s)...")
        for i, process in enumerate(server_processes):
            stop(process)
            print(f"Server {i+1} stopped")
        print("All servers stopped")


if __name__ == '__main__':
    main()
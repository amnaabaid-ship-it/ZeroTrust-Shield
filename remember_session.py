import time
import secrets
import threading
import base64

from http.server import (
    BaseHTTPRequestHandler,
    ThreadingHTTPServer
)

from urllib.parse import urlsplit, parse_qs

import streamlit as st
import secure_access as auth


COOKIE_NAME = "zt_session_8510"
APP_ORIGIN = "http://localhost:8510"
BRIDGE_PORT = 8512

PIXEL = base64.b64decode(
    "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
)


@st.cache_resource
def cookie_bridge():

    pending = {}
    completed = {}
    lock = threading.Lock()

    class CookieHandler(BaseHTTPRequestHandler):

        def log_message(self, *args):
            pass

        def do_GET(self):

            parsed = urlsplit(self.path)

            if parsed.path != "/remember":
                self.send_error(404)
                return

            ref = urlsplit(
                self.headers.get("Referer", "")
            )

            if (
                f"{ref.scheme}://{ref.netloc}" != APP_ORIGIN
                or self.headers.get("Host") != f"localhost:{BRIDGE_PORT}"
            ):
                self.send_error(403)
                return

            ticket = parse_qs(parsed.query).get(
                "ticket", [""]
            )[0]

            with lock:
                entry = pending.pop(ticket, None)

            if not entry or entry["expires"] < time.time():
                self.send_error(403)
                return

            token = entry["token"]

            if not auth.get_session(token, touch=False):
                self.send_error(403)
                return

            self.send_response(200)

            self.send_header(
                "Set-Cookie",
                f"{COOKIE_NAME}={token}; "
                "Path=/_stcore/stream; "
                "HttpOnly; SameSite=Strict; Secure; "
                f"Max-Age={auth.SESSION_SECONDS}"
            )

            self.send_header(
                "Cache-Control",
                "no-store"
            )

            self.send_header(
                "Content-Type",
                "image/gif"
            )

            self.send_header(
                "Content-Length",
                str(len(PIXEL))
            )

            self.end_headers()

            self.wfile.write(PIXEL)

            with lock:
                completed[ticket] = time.time() + 30

    server = ThreadingHTTPServer(
        ("127.0.0.1", BRIDGE_PORT),
        CookieHandler
    )

    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True
    )

    thread.start()

    return pending, completed, lock


def restore_session():

    token = st.context.cookies.get(COOKIE_NAME)

    if token and auth.get_session(
        token,
        touch=False
    ):
        return token

    return None


def begin_persistent_login(token):

    pending, completed, lock = cookie_bridge()

    ticket = secrets.token_urlsafe(32)

    now = time.time()

    with lock:

        for key in list(pending):
            if pending[key]["expires"] < now:
                pending.pop(key, None)

        for key in list(completed):
            if completed[key] < now:
                completed.pop(key, None)

        pending[ticket] = {
            "token": token,
            "expires": now + 20
        }

    st.session_state["_zt_pending_login"] = {
        "ticket": ticket,
        "token": token,
        "expires": now + 20
    }


@st.fragment(run_every=0.5)
def finish_persistent_login():

    state = st.session_state.get(
        "_zt_pending_login"
    )

    if not state:
        return

    pending, completed, lock = cookie_bridge()

    ticket = state["ticket"]

    with lock:

        success = completed.pop(
            ticket, None
        ) is not None

    if success:

        token = state["token"]

        st.session_state.pop(
            "_zt_pending_login", None
        )

        if auth.get_session(token, touch=False):

            st.session_state.access_token = token
            st.session_state.request_result = None

        st.rerun()

    if time.time() > state["expires"]:

        with lock:
            pending.pop(ticket, None)

        auth.logout(state["token"])

        st.session_state.pop(
            "_zt_pending_login", None
        )

        st.session_state["_zt_login_error"] = (
            "Browser session setup failed. Please try again."
        )

        st.rerun()

    st.html(
        f'<img src="http://localhost:{BRIDGE_PORT}/remember'
        f'?ticket={ticket}" width="1" height="1" '
        'alt="" referrerpolicy="origin">'
    )

    st.info("Establishing secure browser session...")


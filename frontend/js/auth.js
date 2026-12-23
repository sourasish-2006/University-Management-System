/**
 * UniversityOS Shared Client Core: API client, XSS-safe UI helpers, and JWT Auth.
 */

window.API_BASE = (() => {
    const { protocol, hostname, port } = window.location;
    if (protocol === 'file:') return 'http://127.0.0.1:5000';
    if ((hostname === 'localhost' || hostname === '127.0.0.1') && port && port !== '5000') {
        return `http://${hostname}:5000`;
    }
    return '';
})();

const TOKEN_KEY = 'universityos_token';
const USER_KEY = 'universityos_user';

const UI = {
    escapeHtml(value) {
        if (value === null || value === undefined) return '';
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    },

    safeUrl(rawUrl, allowHash = true) {
        if (!rawUrl) return '#';
        const val = String(rawUrl).trim();
        if (allowHash && val.startsWith('#')) return val;
        if (val.startsWith('/') && !val.startsWith('//')) return val;
        try {
            const parsed = new URL(val);
            if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
                return parsed.href;
            }
        } catch (_err) {
            return '#';
        }
        return '#';
    },

    formatDate(isoStr) {
        if (!isoStr) return '-';
        const dt = new Date(isoStr);
        if (Number.isNaN(dt.getTime())) return this.escapeHtml(isoStr);
        return dt.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
    },

    formatDateTime(isoStr) {
        if (!isoStr) return '-';
        const dt = new Date(isoStr);
        if (Number.isNaN(dt.getTime())) return this.escapeHtml(isoStr);
        return dt.toLocaleString(undefined, {
            year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
        });
    },

    _ensureToastContainer() {
        let el = document.querySelector('.toast-container');
        if (!el) {
            el = document.createElement('div');
            el.className = 'toast-container';
            el.setAttribute('aria-live', 'polite');
            document.body.appendChild(el);
        }
        return el;
    },

    toast(message, type = 'info', durationMs = 3600) {
        const container = this._ensureToastContainer();
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        container.appendChild(toast);
        setTimeout(() => {
            toast.remove();
        }, durationMs);
    },

    confirm(title, message, confirmLabel = 'Confirm', danger = true) {
        return new Promise((resolve) => {
            const overlay = document.createElement('div');
            overlay.className = 'modal-overlay';
            overlay.innerHTML = `
                <div class="modal-dialog" role="alertdialog" aria-modal="true">
                    <h3>${this.escapeHtml(title)}</h3>
                    <p style="color: var(--text-secondary); font-size: 0.92rem;">${this.escapeHtml(message)}</p>
                    <div class="modal-actions">
                        <button type="button" class="btn btn-secondary" data-action="cancel">Cancel</button>
                        <button type="button" class="btn ${danger ? 'btn-danger' : 'btn-primary'}" data-action="confirm">${this.escapeHtml(confirmLabel)}</button>
                    </div>
                </div>
            `;
            const cleanup = (result) => {
                overlay.remove();
                resolve(result);
            };
            overlay.querySelector('[data-action="cancel"]').addEventListener('click', () => cleanup(false));
            overlay.querySelector('[data-action="confirm"]').addEventListener('click', () => cleanup(true));
            overlay.addEventListener('click', (e) => {
                if (e.target === overlay) cleanup(false);
            });
            document.body.appendChild(overlay);
        });
    },

    setStatus(el, message, type = 'info') {
        if (!el) return;
        el.textContent = message;
        el.className = `status-msg ${type}`;
    },

    renderPagination(container, pagination, onPage) {
        if (!container) return;
        if (!pagination || pagination.total === 0) {
            container.innerHTML = '';
            return;
        }
        container.innerHTML = `
            <span>Page ${pagination.page} of ${Math.max(1, pagination.pages)} (${pagination.total} total)</span>
            <div class="pagination-btns">
                <button type="button" class="btn btn-secondary btn-sm" data-page="${pagination.page - 1}" ${pagination.has_prev ? '' : 'disabled'}>Prev</button>
                <button type="button" class="btn btn-secondary btn-sm" data-page="${pagination.page + 1}" ${pagination.has_next ? '' : 'disabled'}>Next</button>
            </div>
        `;
        container.querySelectorAll('button[data-page]').forEach((btn) => {
            btn.addEventListener('click', () => {
                const target = Number(btn.dataset.page);
                if (!btn.disabled && target >= 1) onPage(target);
            });
        });
    },

    bindSidebar() {
        const toggle = document.getElementById('menu-toggle');
        const sidebar = document.querySelector('.sidebar');
        const backdrop = document.getElementById('sidebar-backdrop');
        if (!toggle || !sidebar) return;

        const close = () => {
            sidebar.classList.remove('open');
            if (backdrop) backdrop.classList.remove('open');
        };
        toggle.addEventListener('click', () => {
            sidebar.classList.toggle('open');
            if (backdrop) backdrop.classList.toggle('open');
        });
        if (backdrop) backdrop.addEventListener('click', close);
        sidebar.querySelectorAll('.nav-item').forEach((item) => {
            item.addEventListener('click', close);
        });
    }
};

const Api = {
    getToken() {
        return sessionStorage.getItem(TOKEN_KEY);
    },

    async request(path, options = {}) {
        const headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
        const token = this.getToken();
        if (token && options.auth !== false) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const fetchOpts = {
            method: options.method || 'GET',
            headers
        };
        if (options.body !== undefined) {
            fetchOpts.body = typeof options.body === 'string' ? options.body : JSON.stringify(options.body);
        }

        const res = await fetch(`${window.API_BASE}${path}`, fetchOpts);
        let data = null;
        try {
            data = await res.json();
        } catch (_err) {
            data = null;
        }

        if (!res.ok) {
            const err = new Error((data && data.error) || `Request failed (${res.status})`);
            err.status = res.status;
            err.data = data;
            if (res.status === 401 && options.redirectOn401 !== false && token) {
                Auth.clearSession();
                window.location.href = 'login.html';
            }
            throw err;
        }
        return data;
    }
};

const Auth = {
    getStoredUser() {
        try {
            const raw = sessionStorage.getItem(USER_KEY);
            return raw ? JSON.parse(raw) : null;
        } catch (_err) {
            return null;
        }
    },

    clearSession() {
        sessionStorage.removeItem(TOKEN_KEY);
        sessionStorage.removeItem(USER_KEY);
        // Clean up legacy key if present
        sessionStorage.removeItem('ums_session');
    },

    async login(role, username, password) {
        const result = await Api.request('/api/auth/login', {
            method: 'POST',
            auth: false,
            redirectOn401: false,
            body: { role, username, password }
        });
        sessionStorage.setItem(TOKEN_KEY, result.access_token);
        sessionStorage.setItem(USER_KEY, JSON.stringify(result.user));
        return result.user;
    },

    async register(payload) {
        const result = await Api.request('/api/auth/register', {
            method: 'POST',
            auth: false,
            redirectOn401: false,
            body: payload
        });
        sessionStorage.setItem(TOKEN_KEY, result.access_token);
        sessionStorage.setItem(USER_KEY, JSON.stringify(result.user));
        return result.user;
    },

    async logout() {
        try {
            if (Api.getToken()) {
                await Api.request('/api/auth/logout', { method: 'POST', redirectOn401: false });
            }
        } catch (_err) {
            // Proceed to clear local session regardless of network failure
        } finally {
            this.clearSession();
            window.location.href = 'login.html';
        }
    },

    async requireSession(requiredRole) {
        const token = Api.getToken();
        if (!token) {
            this.clearSession();
            window.location.href = 'login.html';
            return null;
        }
        try {
            const data = await Api.request('/api/auth/me', { redirectOn401: false });
            const user = data.user;
            if (requiredRole && user.role !== requiredRole) {
                UI.toast(`Unauthorized for ${requiredRole} portal.`, 'error');
                this.clearSession();
                window.location.href = 'login.html';
                return null;
            }
            sessionStorage.setItem(USER_KEY, JSON.stringify(user));
            return user;
        } catch (_err) {
            this.clearSession();
            window.location.href = 'login.html';
            return null;
        }
    },

    async updateProfile(payload) {
        const data = await Api.request('/api/auth/me', {
            method: 'PATCH',
            body: payload
        });
        if (data.access_token) {
            sessionStorage.setItem(TOKEN_KEY, data.access_token);
        }
        if (data.user) {
            sessionStorage.setItem(USER_KEY, JSON.stringify(data.user));
        }
        return data.user;
    }
};

window.UI = UI;
window.Api = Api;
window.Auth = Auth;

/**
 * UniversityOS Login, Student Sign Up & Token-Based Password Reset Controller.
 */

document.addEventListener('DOMContentLoaded', () => {
    const ROLE_REDIRECTS = {
        student: 'student.html',
        faculty: 'faculty.html',
        admin: 'admin.html'
    };
    const ROLE_LABELS = {
        student: 'Student',
        faculty: 'Faculty',
        admin: 'Admin'
    };

    const params = new URLSearchParams(window.location.search);
    let activeRole = ROLE_REDIRECTS[params.get('role')] ? params.get('role') : 'student';

    const modeTabs = document.querySelectorAll('.role-tab[data-mode]');
    const loginPanel = document.getElementById('login-panel');
    const signupPanel = document.getElementById('signup-panel');
    const roleTabs = document.querySelectorAll('.role-tab[data-role]');
    const submitBtn = document.getElementById('login-submit-btn');
    const loginForm = document.getElementById('login-form');
    const loginMsg = document.getElementById('login-msg');
    const signupForm = document.getElementById('signup-form');
    const signupBtn = document.getElementById('signup-submit-btn');
    const signupMsg = document.getElementById('signup-msg');

    function setMode(mode) {
        const isSignup = mode === 'signup';
        modeTabs.forEach((tab) => {
            const selected = tab.dataset.mode === (isSignup ? 'signup' : 'login');
            tab.classList.toggle('active', selected);
            tab.setAttribute('aria-selected', String(selected));
        });
        loginPanel.classList.toggle('hidden', isSignup);
        signupPanel.classList.toggle('hidden', !isSignup);
        UI.setStatus(loginMsg, '', 'info');
        UI.setStatus(signupMsg, '', 'info');
        if (isSignup) loadSignupDepartments();
    }

    function setRole(role) {
        activeRole = role;
        roleTabs.forEach((tab) => {
            const selected = tab.dataset.role === role;
            tab.classList.toggle('active', selected);
            tab.setAttribute('aria-selected', String(selected));
        });
        submitBtn.textContent = `Sign In as ${ROLE_LABELS[role]}`;
        UI.setStatus(loginMsg, '', 'info');
    }

    let deptsLoaded = false;
    async function loadSignupDepartments() {
        if (deptsLoaded) return;
        const select = document.getElementById('su-dept');
        if (!select) return;
        try {
            const depts = await Api.request('/api/departments', { auth: false, redirectOn401: false });
            const list = Array.isArray(depts) ? depts : (depts.items || []);
            select.innerHTML = '<option value="">Select (optional)</option>' +
                list.map((d) => `<option value="${d.id}">${UI.escapeHtml(d.name)}</option>`).join('');
            deptsLoaded = true;
        } catch (_err) {
            // Department is optional during signup
        }
    }

    modeTabs.forEach((tab) => tab.addEventListener('click', () => setMode(tab.dataset.mode)));
    roleTabs.forEach((tab) => tab.addEventListener('click', () => setRole(tab.dataset.role)));
    document.getElementById('switch-to-signup').addEventListener('click', () => setMode('signup'));
    document.getElementById('switch-to-login').addEventListener('click', () => setMode('login'));

    setRole(activeRole);
    setMode(params.get('mode') === 'signup' ? 'signup' : 'login');

    // Login submit
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('login-username').value.trim();
        const password = document.getElementById('login-password').value;

        if (!username || !password) {
            UI.setStatus(loginMsg, 'Please enter both username and password.', 'error');
            return;
        }

        submitBtn.disabled = true;
        UI.setStatus(loginMsg, 'Authenticating...', 'info');
        try {
            await Auth.login(activeRole, username, password);
            window.location.href = ROLE_REDIRECTS[activeRole];
        } catch (err) {
            UI.setStatus(loginMsg, err.message || 'Invalid credentials.', 'error');
        } finally {
            submitBtn.disabled = false;
        }
    });

    // Sign Up submit
    signupForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fullName = document.getElementById('su-fullname').value.trim();
        const username = document.getElementById('su-username').value.trim();
        const email = document.getElementById('su-email').value.trim();
        const regNo = document.getElementById('su-regno').value.trim();
        const deptVal = document.getElementById('su-dept').value;
        const program = document.getElementById('su-program').value.trim();
        const semester = Number(document.getElementById('su-semester').value) || 1;
        const password = document.getElementById('su-password').value;
        const confirmPw = document.getElementById('su-confirm').value;

        if (!fullName || !username || !email || !password) {
            UI.setStatus(signupMsg, 'Please fill in all required fields.', 'error');
            return;
        }
        if (password !== confirmPw) {
            UI.setStatus(signupMsg, 'Passwords do not match.', 'error');
            return;
        }

        const payload = {
            full_name: fullName,
            username,
            email,
            password,
            semester
        };
        if (regNo) payload.registration_number = regNo;
        if (deptVal) payload.department_id = Number(deptVal);
        if (program) payload.program = program;

        signupBtn.disabled = true;
        UI.setStatus(signupMsg, 'Creating your account...', 'info');
        try {
            await Auth.register(payload);
            window.location.href = 'student.html';
        } catch (err) {
            UI.setStatus(signupMsg, err.message || 'Registration failed.', 'error');
        } finally {
            signupBtn.disabled = false;
        }
    });

    // Password reset modals
    const openModal = (id) => document.getElementById(id).classList.remove('hidden');
    const closeModal = (id) => document.getElementById(id).classList.add('hidden');

    document.getElementById('open-reset-request').addEventListener('click', () => openModal('reset-request-modal'));
    document.getElementById('open-reset-confirm').addEventListener('click', () => openModal('reset-confirm-modal'));
    document.querySelectorAll('[data-close-modal]').forEach((btn) => {
        btn.addEventListener('click', () => closeModal(btn.dataset.closeModal));
    });

    document.getElementById('reset-request-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('rr-msg');
        const username = document.getElementById('rr-username').value.trim();
        UI.setStatus(msg, 'Submitting request...', 'info');
        try {
            const data = await Api.request('/api/auth/forgot-password', {
                method: 'POST',
                auth: false,
                redirectOn401: false,
                body: { username }
            });
            let text = data.message;
            if (data.dev_reset_token) {
                text += ` (Dev token: ${data.dev_reset_token})`;
                document.getElementById('rc-token').value = data.dev_reset_token;
            }
            UI.setStatus(msg, text, 'success');
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('reset-confirm-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('rc-msg');
        const token = document.getElementById('rc-token').value.trim();
        const newPassword = document.getElementById('rc-password').value;
        UI.setStatus(msg, 'Resetting password...', 'info');
        try {
            const data = await Api.request('/api/auth/reset-password', {
                method: 'POST',
                auth: false,
                redirectOn401: false,
                body: { token, new_password: newPassword }
            });
            UI.setStatus(msg, data.message, 'success');
            document.getElementById('reset-confirm-form').reset();
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });
});

/**
 * UniversityOS Student Portal Controller (Live API integration, XSS-safe, CSP-safe).
 */

const STU_TITLES = {
    overview: 'Student Overview',
    courses: 'My Enrolled Courses',
    attendance: 'Attendance Record',
    assignments: 'Assignments',
    results: 'Examination Results',
    timetable: 'Weekly Timetable',
    notifications: 'Notifications',
    settings: 'Profile & Settings'
};

document.addEventListener('DOMContentLoaded', async () => {
    UI.bindSidebar();
    const user = await Auth.requireSession('student');
    if (!user) return;

    document.getElementById('current-user-label').textContent = user.full_name || user.username;
    document.getElementById('set-fullname').value = user.full_name || '';
    document.getElementById('set-email').value = user.email || '';

    document.getElementById('logout-btn').addEventListener('click', () => Auth.logout());
    document.getElementById('close-submit-modal').addEventListener('click', () => {
        document.getElementById('submit-modal').classList.add('hidden');
    });

    bindStudentNav();
    bindStudentForms();
    bindStudentActions();

    await loadStudentOverview();
});

function bindStudentNav() {
    document.querySelectorAll('.sidebar .nav-item[data-view]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const view = btn.dataset.view;
            document.querySelectorAll('.sidebar .nav-item[data-view]').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            document.querySelectorAll('.portal-view').forEach((v) => v.classList.add('hidden'));
            document.getElementById(`view-${view}`).classList.remove('hidden');
            document.getElementById('page-title').textContent = STU_TITLES[view] || view;

            if (view === 'overview' || view === 'courses') loadStudentOverview();
            if (view === 'attendance') loadStudentAttendance();
            if (view === 'assignments') loadStudentAssignments();
            if (view === 'results') loadStudentResults();
            if (view === 'timetable') loadStudentTimetable();
            if (view === 'notifications') loadStudentNotifications();
        });
    });
}

async function loadStudentOverview() {
    const kpiGrid = document.getElementById('student-kpis');
    const profileBox = document.getElementById('student-profile-box');
    const upcomingBox = document.getElementById('student-upcoming-box');
    const coursesBody = document.getElementById('student-courses-tbody');

    try {
        const data = await Api.request('/api/student/dashboard');
        const courses = data.enrolled_courses || [];
        const att = data.attendance || { percentage: 0, total: 0 };

        const kpis = [
            ['Attendance', `${att.percentage}%`, `${att.total} classes recorded`],
            ['GPA', data.gpa.toFixed(2), '10-point scale'],
            ['Enrolled Courses', courses.length, 'Active term'],
            ['Upcoming Exams', (data.upcoming_exams || []).length, `${(data.upcoming_assignments || []).length} upcoming assignments`]
        ];
        kpiGrid.innerHTML = kpis.map(([l, v, s]) => `
            <div class="kpi-card">
                <span class="kpi-label">${UI.escapeHtml(l)}</span>
                <span class="kpi-value">${UI.escapeHtml(v)}</span>
                <span class="kpi-sub">${UI.escapeHtml(s)}</span>
            </div>
        `).join('');

        if (data.student) {
            const s = data.student;
            profileBox.innerHTML = `
                <p><strong>Registration No:</strong> ${UI.escapeHtml(s.registration_number)}</p>
                <p style="margin-top:0.35rem;"><strong>Department:</strong> ${UI.escapeHtml(s.department_name || 'Unassigned')}</p>
                <p style="margin-top:0.35rem;"><strong>Program:</strong> ${UI.escapeHtml(s.program || '-')}</p>
                <p style="margin-top:0.35rem;"><strong>Semester:</strong> ${s.semester}</p>
                <p style="margin-top:0.35rem;"><strong>Status:</strong> <span class="badge badge-green">${UI.escapeHtml(s.status)}</span></p>
            `;
        } else {
            profileBox.innerHTML = '<div class="empty-state">Student profile is not linked yet. Please contact an administrator.</div>';
        }

        const upcoming = [
            ...(data.upcoming_assignments || []).map((a) => `<div class="notification-item"><div><strong>${UI.escapeHtml(a.title)}</strong><div class="notification-meta">${UI.escapeHtml(a.course_code)} · Due ${UI.formatDateTime(a.due_date)}</div></div><span class="badge badge-amber">Assignment</span></div>`),
            ...(data.upcoming_exams || []).map((e) => `<div class="notification-item"><div><strong>${UI.escapeHtml(e.title)}</strong><div class="notification-meta">${UI.escapeHtml(e.course_code)} · ${UI.escapeHtml(e.exam_date)} ${UI.escapeHtml(e.start_time)}</div></div><span class="badge badge-blue">Exam</span></div>`)
        ];
        upcomingBox.innerHTML = upcoming.length ? upcoming.join('') : '<div class="empty-state">No upcoming deadlines or exams.</div>';

        coursesBody.innerHTML = courses.length
            ? courses.map((c) => `
                <tr>
                    <td><strong>${UI.escapeHtml(c.course_code)}</strong></td>
                    <td>${UI.escapeHtml(c.course_title)}</td>
                    <td>${c.credits ?? '-'}</td>
                    <td>${UI.escapeHtml(c.academic_term)}</td>
                    <td><span class="badge badge-green">${UI.escapeHtml(c.status)}</span></td>
                </tr>
            `).join('')
            : '<tr><td colspan="5" class="empty-state">No enrolled courses yet.</td></tr>';
    } catch (err) {
        kpiGrid.innerHTML = `<div class="error-state">${UI.escapeHtml(err.message)}</div>`;
    }
}

async function loadStudentAttendance() {
    const summaryBox = document.getElementById('student-attendance-summary');
    const tbody = document.getElementById('student-attendance-tbody');
    try {
        const data = await Api.request('/api/attendance?per_page=50');
        const s = data.summary || { percentage: 0, present: 0, absent: 0, late: 0, excused: 0, total: 0 };
        summaryBox.innerHTML = `
            <div class="bar-row">
                <div class="bar-row-meta">
                    <span>Overall Attendance: <strong>${s.percentage}%</strong></span>
                    <span>${s.present} Present · ${s.late} Late · ${s.absent} Absent · ${s.excused} Excused</span>
                </div>
                <div class="progress-track"><div class="progress-fill" style="width:${s.percentage}%"></div></div>
            </div>
        `;
        tbody.innerHTML = data.items.length
            ? data.items.map((r) => `
                <tr>
                    <td>${UI.escapeHtml(r.date)}</td>
                    <td><strong>${UI.escapeHtml(r.course_code)}</strong> ${UI.escapeHtml(r.course_title || '')}</td>
                    <td><span class="badge ${r.status === 'present' ? 'badge-green' : r.status === 'absent' ? 'badge-red' : 'badge-amber'}">${UI.escapeHtml(r.status)}</span></td>
                    <td>${UI.escapeHtml(r.remarks || '-')}</td>
                </tr>
            `).join('')
            : '<tr><td colspan="4" class="empty-state">No attendance records yet.</td></tr>';
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="4" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadStudentAssignments() {
    const list = document.getElementById('student-assignments-list');
    try {
        const data = await Api.request('/api/assignments?per_page=50');
        if (!data.items.length) {
            list.innerHTML = '<div class="empty-state">No assignments posted for your courses yet.</div>';
            return;
        }
        list.innerHTML = data.items.map((a) => {
            const sub = a.my_submission;
            const status = sub ? sub.status : 'pending';
            const badgeClass = status === 'graded' ? 'badge-green' : status === 'submitted' ? 'badge-blue' : status === 'late' ? 'badge-red' : 'badge-amber';
            return `
                <div class="assignment-card">
                    <div>
                        <strong>${UI.escapeHtml(a.title)}</strong> <span class="badge ${badgeClass}">${UI.escapeHtml(status)}</span>
                        <div class="assignment-meta">${UI.escapeHtml(a.course_code)} · Due ${UI.formatDateTime(a.due_date)} · Max ${a.max_score} pts</div>
                        ${a.description ? `<p style="font-size:0.86rem; color:var(--text-secondary); margin-top:0.4rem;">${UI.escapeHtml(a.description)}</p>` : ''}
                        ${sub && sub.score !== null ? `<div class="assignment-meta" style="color:#6ee7b7;">Score: ${sub.score}/${a.max_score} ${sub.feedback ? `· Feedback: ${UI.escapeHtml(sub.feedback)}` : ''}</div>` : ''}
                    </div>
                    <button type="button" class="btn btn-primary btn-sm" data-open-submit="${a.id}" data-submit-title="${UI.escapeHtml(a.title)}">${sub ? 'Resubmit' : 'Submit'}</button>
                </div>
            `;
        }).join('');
    } catch (err) {
        list.innerHTML = `<div class="error-state">${UI.escapeHtml(err.message)}</div>`;
    }
}

async function loadStudentResults() {
    const tbody = document.getElementById('student-results-tbody');
    const gpaBadge = document.getElementById('student-gpa-badge');
    try {
        const data = await Api.request('/api/student/me/results');
        gpaBadge.textContent = `GPA: ${(data.gpa || 0).toFixed(2)}`;
        const rows = [];

        (data.results || []).forEach((r) => {
            rows.push(`
                <tr>
                    <td><strong>${UI.escapeHtml(r.course_code)}</strong> ${UI.escapeHtml(r.examination_title || '')}</td>
                    <td>${UI.escapeHtml(r.semester || '-')}</td>
                    <td>${r.marks_obtained} / ${r.max_marks}</td>
                    <td><span class="badge badge-green">${UI.escapeHtml(r.grade)}</span></td>
                    <td>${r.credits ?? '-'}</td>
                </tr>
            `);
        });
        (data.legacy_results || []).forEach((r) => {
            rows.push(`
                <tr>
                    <td>${UI.escapeHtml(r.subject)}</td>
                    <td>${UI.escapeHtml(r.semester || '-')}</td>
                    <td>—</td>
                    <td><span class="badge badge-blue">${UI.escapeHtml(r.grade)}</span></td>
                    <td>${r.credits}</td>
                </tr>
            `);
        });

        tbody.innerHTML = rows.length
            ? rows.join('')
            : '<tr><td colspan="5" class="empty-state">No published examination results yet.</td></tr>';
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="5" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadStudentTimetable() {
    const tbody = document.getElementById('student-timetable-tbody');
    try {
        const data = await Api.request('/api/timetable');
        if (!data.items.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No timetable entries for your enrolled courses yet.</td></tr>';
            return;
        }
        tbody.innerHTML = data.items.map((s) => `
            <tr>
                <td>${UI.escapeHtml(s.day_of_week)}</td>
                <td>${UI.escapeHtml(s.start_time)} - ${UI.escapeHtml(s.end_time)}</td>
                <td><strong>${UI.escapeHtml(s.course_code)}</strong> ${UI.escapeHtml(s.course_title || '')}</td>
                <td>${UI.escapeHtml(s.faculty_name || '-')}</td>
                <td>${UI.escapeHtml(s.classroom)}</td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="5" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadStudentNotifications() {
    const list = document.getElementById('student-notifications-list');
    try {
        const data = await Api.request('/api/notifications?per_page=25');
        if (!data.items.length) {
            list.innerHTML = '<div class="empty-state">No notifications right now.</div>';
            return;
        }
        list.innerHTML = data.items.map((n) => `
            <div class="notification-item ${n.is_read ? '' : 'unread'}">
                <div>
                    <strong>${UI.escapeHtml(n.title)}</strong>
                    <p style="font-size:0.86rem; color:var(--text-secondary); margin-top:0.2rem;">${UI.escapeHtml(n.message)}</p>
                    <div class="notification-meta"><span class="badge badge-blue">${UI.escapeHtml(n.category)}</span> ${UI.formatDateTime(n.created_at)}</div>
                </div>
                ${!n.is_read ? `<button type="button" class="btn btn-secondary btn-sm" data-mark-read="${n.id}">Mark Read</button>` : '<span class="badge badge-gray">Read</span>'}
            </div>
        `).join('');
    } catch (err) {
        list.innerHTML = `<div class="error-state">${UI.escapeHtml(err.message)}</div>`;
    }
}

function bindStudentForms() {
    document.getElementById('submit-assignment-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('submit-msg');
        const asgId = document.getElementById('submit-asg-id').value;
        try {
            await Api.request(`/api/assignments/${asgId}/submit`, {
                method: 'POST',
                body: {
                    content: document.getElementById('submit-content').value.trim() || null,
                    submission_url: document.getElementById('submit-url').value.trim() || null
                }
            });
            UI.toast('Assignment submitted', 'success');
            document.getElementById('submit-modal').classList.add('hidden');
            e.target.reset();
            UI.setStatus(msg, '', 'info');
            loadStudentAssignments();
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('settings-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('settings-msg');
        const payload = {
            full_name: document.getElementById('set-fullname').value.trim(),
            email: document.getElementById('set-email').value.trim()
        };
        const newUsername = document.getElementById('new-username').value.trim();
        const newPassword = document.getElementById('new-password').value;
        const currentPassword = document.getElementById('current-password').value;
        if (newUsername) payload.new_username = newUsername;
        if (newPassword) {
            payload.new_password = newPassword;
            payload.current_password = currentPassword;
        }
        try {
            const updated = await Auth.updateProfile(payload);
            document.getElementById('current-user-label').textContent = updated.full_name || updated.username;
            document.getElementById('current-password').value = '';
            document.getElementById('new-password').value = '';
            UI.setStatus(msg, 'Profile updated successfully.', 'success');
            UI.toast('Profile updated', 'success');
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });
}

function bindStudentActions() {
    document.body.addEventListener('click', async (e) => {
        const btn = e.target.closest('button');
        if (!btn) return;
        if (btn.dataset.openSubmit) {
            document.getElementById('submit-asg-id').value = btn.dataset.openSubmit;
            document.getElementById('submit-modal-title').textContent = `Submit — ${btn.dataset.submitTitle}`;
            document.getElementById('submit-modal').classList.remove('hidden');
        } else if (btn.dataset.markRead) {
            try {
                await Api.request(`/api/notifications/${btn.dataset.markRead}/read`, { method: 'PATCH' });
                loadStudentNotifications();
            } catch (err) { UI.toast(err.message, 'error'); }
        }
    });
}

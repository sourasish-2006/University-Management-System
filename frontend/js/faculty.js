/**
 * UniversityOS Faculty Portal Controller (Live API integration, XSS-safe, CSP-safe).
 */

const FacultyState = {
    user: null,
    dashboard: null,
    courses: []
};

const FAC_TITLES = {
    overview: 'Faculty Overview',
    courses: 'Courses & Enrolled Students',
    attendance: 'Attendance Management',
    assignments: 'Assignments & Grading',
    exams: 'Examinations & Results',
    timetable: 'Teaching Timetable',
    notifications: 'Notifications',
    settings: 'Profile & Settings'
};

document.addEventListener('DOMContentLoaded', async () => {
    UI.bindSidebar();
    const user = await Auth.requireSession('faculty');
    if (!user) return;
    FacultyState.user = user;

    document.getElementById('current-user-label').textContent = user.full_name || user.username;
    document.getElementById('set-fullname').value = user.full_name || '';
    document.getElementById('set-email').value = user.email || '';
    document.getElementById('att-date').value = new Date().toISOString().slice(0, 10);

    document.getElementById('logout-btn').addEventListener('click', () => Auth.logout());
    bindFacultyNav();
    bindFacultyForms();
    bindFacultyActions();

    await loadFacultyOverview();
});

function bindFacultyNav() {
    document.querySelectorAll('.sidebar .nav-item[data-view]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const view = btn.dataset.view;
            document.querySelectorAll('.sidebar .nav-item[data-view]').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            document.querySelectorAll('.portal-view').forEach((v) => v.classList.add('hidden'));
            document.getElementById(`view-${view}`).classList.remove('hidden');
            document.getElementById('page-title').textContent = FAC_TITLES[view] || view;

            if (view === 'overview') loadFacultyOverview();
            if (view === 'courses') loadFacultyStudents();
            if (view === 'assignments') loadFacultyAssignments();
            if (view === 'exams') loadFacultyExams();
            if (view === 'timetable') loadFacultyTimetable();
            if (view === 'notifications') loadFacultyNotifications();
        });
    });
}

function populateCourseSelects(courses) {
    const opts = courses.length
        ? courses.map((c) => `<option value="${c.id}">${UI.escapeHtml(c.course_code)} — ${UI.escapeHtml(c.title)}</option>`).join('')
        : '<option value="">No assigned courses</option>';
    ['students-course-filter', 'att-course', 'asg-course', 'exam-course'].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.innerHTML = opts;
    });
}

async function loadFacultyOverview() {
    const kpiGrid = document.getElementById('faculty-kpis');
    const profileBox = document.getElementById('faculty-profile-summary');
    const examBox = document.getElementById('faculty-upcoming-exams');
    try {
        const data = await Api.request('/api/faculty/dashboard');
        FacultyState.dashboard = data;
        FacultyState.courses = data.courses || [];
        populateCourseSelects(FacultyState.courses);

        const kpis = [
            ['Assigned Courses', FacultyState.courses.length, 'Active teaching load'],
            ['Enrolled Students', data.total_students, 'Across your courses'],
            ['Attendance Rate', `${data.attendance.percentage}%`, `${data.attendance.total} records`],
            ['Assignments', data.assignments_count, `${data.pending_submissions || 0} pending review`]
        ];
        kpiGrid.innerHTML = kpis.map(([l, v, s]) => `
            <div class="kpi-card">
                <span class="kpi-label">${UI.escapeHtml(l)}</span>
                <span class="kpi-value">${UI.escapeHtml(v)}</span>
                <span class="kpi-sub">${UI.escapeHtml(s)}</span>
            </div>
        `).join('');

        const f = data.faculty;
        if (f) {
            profileBox.innerHTML = `
                <p><strong>Employee ID:</strong> ${UI.escapeHtml(f.employee_id)}</p>
                <p style="margin-top:0.35rem;"><strong>Department:</strong> ${UI.escapeHtml(f.department_name || 'Unassigned')}</p>
                <p style="margin-top:0.35rem;"><strong>Designation:</strong> ${UI.escapeHtml(f.designation || '-')}</p>
                <p style="margin-top:0.35rem;"><strong>Office:</strong> ${UI.escapeHtml(f.office_location || '-')}</p>
            `;
        } else {
            profileBox.innerHTML = '<div class="empty-state">Faculty profile has not been linked by an administrator yet.</div>';
        }

        const coursesGrid = document.getElementById('faculty-courses-grid');
        if (!FacultyState.courses.length) {
            coursesGrid.innerHTML = '<div class="empty-state">No courses assigned yet.</div>';
        } else {
            coursesGrid.innerHTML = FacultyState.courses.map((c) => `
                <div class="course-chip">
                    <span class="badge badge-blue" style="align-self:flex-start;">${UI.escapeHtml(c.course_code)}</span>
                    <h3>${UI.escapeHtml(c.title)}</h3>
                    <p>${c.credits} credits · ${c.enrolled_count} enrolled</p>
                </div>
            `).join('');
        }

        if (!data.upcoming_exams || !data.upcoming_exams.length) {
            examBox.innerHTML = '<div class="empty-state">No upcoming examinations scheduled.</div>';
        } else {
            examBox.innerHTML = data.upcoming_exams.map((e) => `
                <div class="notification-item">
                    <div>
                        <strong>${UI.escapeHtml(e.title)}</strong>
                        <div class="notification-meta">${UI.escapeHtml(e.course_code)} · ${UI.escapeHtml(e.exam_date)} ${UI.escapeHtml(e.start_time)}-${UI.escapeHtml(e.end_time)}</div>
                    </div>
                    <span class="badge badge-amber">${UI.escapeHtml(e.exam_type)}</span>
                </div>
            `).join('');
        }
    } catch (err) {
        kpiGrid.innerHTML = `<div class="error-state">${UI.escapeHtml(err.message)}</div>`;
    }
}

async function loadFacultyStudents() {
    const courseId = document.getElementById('students-course-filter').value;
    const tbody = document.getElementById('faculty-students-tbody');
    if (!courseId) {
        tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No assigned course selected.</td></tr>';
        return;
    }
    try {
        const data = await Api.request(`/api/courses/${courseId}/enrollments`);
        if (!data.enrollments.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No students enrolled in this course yet.</td></tr>';
            return;
        }
        tbody.innerHTML = data.enrollments.map((e) => `
            <tr>
                <td><strong>${UI.escapeHtml(e.registration_number)}</strong></td>
                <td>${UI.escapeHtml(e.student_name)}</td>
                <td>${UI.escapeHtml(e.course_code)}</td>
                <td>${UI.escapeHtml(e.academic_term)}</td>
                <td><span class="badge badge-green">${UI.escapeHtml(e.status)}</span></td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="5" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadAttendanceRoster() {
    const courseId = document.getElementById('att-course').value;
    const tbody = document.getElementById('att-roster-tbody');
    const reportDiv = document.getElementById('att-report-container');
    if (!courseId) {
        UI.toast('Please select an assigned course.', 'warning');
        return;
    }
    try {
        const [enrData, report] = await Promise.all([
            Api.request(`/api/courses/${courseId}/enrollments`),
            Api.request(`/api/attendance/report?course_id=${courseId}`)
        ]);
        if (!enrData.enrollments.length) {
            tbody.innerHTML = '<tr><td colspan="4" class="empty-state">No enrolled students found.</td></tr>';
        } else {
            tbody.innerHTML = enrData.enrollments.map((e) => `
                <tr data-student-id="${e.student_id}">
                    <td>${UI.escapeHtml(e.registration_number)}</td>
                    <td>${UI.escapeHtml(e.student_name)}</td>
                    <td>
                        <select class="input" data-att-status style="max-width:140px;">
                            <option value="present">Present</option>
                            <option value="absent">Absent</option>
                            <option value="late">Late</option>
                            <option value="excused">Excused</option>
                        </select>
                    </td>
                    <td><input class="input" data-att-remarks placeholder="Optional"></td>
                </tr>
            `).join('');
        }

        if (!report.students.length) {
            reportDiv.innerHTML = '<div class="empty-state">No attendance records yet.</div>';
        } else {
            reportDiv.innerHTML = `
                <p style="margin-bottom:0.75rem; color:var(--text-secondary);">Overall course attendance: <strong>${report.overall.percentage}%</strong></p>
                <div class="table-wrap"><table class="data-table">
                    <thead><tr><th>Reg. No</th><th>Student</th><th>Present</th><th>Absent</th><th>Late</th><th>Attendance %</th></tr></thead>
                    <tbody>${report.students.map((s) => `
                        <tr>
                            <td>${UI.escapeHtml(s.registration_number)}</td>
                            <td>${UI.escapeHtml(s.student_name)}</td>
                            <td>${s.present}</td><td>${s.absent}</td><td>${s.late}</td>
                            <td><span class="badge ${s.percentage >= 75 ? 'badge-green' : 'badge-red'}">${s.percentage}%</span></td>
                        </tr>
                    `).join('')}</tbody>
                </table></div>
            `;
        }
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="4" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadFacultyAssignments() {
    const tbody = document.getElementById('assignments-tbody');
    try {
        const data = await Api.request('/api/assignments?per_page=50');
        if (!data.items.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No assignments created yet.</td></tr>';
            return;
        }
        tbody.innerHTML = data.items.map((a) => `
            <tr>
                <td><strong>${UI.escapeHtml(a.title)}</strong></td>
                <td>${UI.escapeHtml(a.course_code)}</td>
                <td>${UI.formatDateTime(a.due_date)}</td>
                <td>${a.submission_count ?? 0}</td>
                <td class="table-actions">
                    <button type="button" class="btn btn-secondary btn-sm" data-view-subs="${a.id}" data-asg-title="${UI.escapeHtml(a.title)}" data-asg-max="${a.max_score}">Submissions</button>
                    <button type="button" class="btn btn-danger btn-sm" data-delete-asg="${a.id}">Delete</button>
                </td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="5" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadSubmissions(assignmentId, title, maxScore) {
    const card = document.getElementById('submissions-card');
    const tbody = document.getElementById('submissions-tbody');
    document.getElementById('submissions-heading').textContent = `Submissions — ${title}`;
    card.classList.remove('hidden');
    try {
        const data = await Api.request(`/api/assignments/${assignmentId}/submissions`);
        if (!data.submissions.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No submissions yet.</td></tr>';
            return;
        }
        tbody.innerHTML = data.submissions.map((s) => `
            <tr>
                <td>${UI.escapeHtml(s.student_name)}<br><small style="color:var(--text-muted)">${UI.escapeHtml(s.registration_number)}</small></td>
                <td>${UI.formatDateTime(s.submitted_at)}</td>
                <td>${UI.escapeHtml(s.content || '')} ${s.submission_url ? `<a href="${UI.escapeHtml(UI.safeUrl(s.submission_url, false))}" target="_blank" rel="noopener noreferrer" style="color:#93c5fd;">Link</a>` : ''}</td>
                <td><span class="badge ${s.status === 'graded' ? 'badge-green' : 'badge-amber'}">${UI.escapeHtml(s.status)}</span></td>
                <td>
                    <div style="display:flex; gap:0.4rem; align-items:center;">
                        <input class="input" type="number" step="0.5" min="0" max="${maxScore}" value="${s.score ?? ''}" placeholder="/${maxScore}" style="max-width:85px;" data-score-input="${s.id}">
                        <button type="button" class="btn btn-primary btn-sm" data-grade-sub="${s.id}">Save</button>
                    </div>
                </td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="5" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadFacultyExams() {
    const tbody = document.getElementById('exams-tbody');
    try {
        const data = await Api.request('/api/examinations?per_page=50');
        if (!data.items.length) {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No examinations scheduled yet.</td></tr>';
            return;
        }
        tbody.innerHTML = data.items.map((e) => `
            <tr>
                <td><strong>${UI.escapeHtml(e.title)}</strong> <span class="badge badge-gray">${UI.escapeHtml(e.exam_type)}</span></td>
                <td>${UI.escapeHtml(e.course_code)}</td>
                <td>${UI.escapeHtml(e.exam_date)} ${UI.escapeHtml(e.start_time)}-${UI.escapeHtml(e.end_time)}</td>
                <td>${UI.escapeHtml(e.room || '-')}</td>
                <td><span class="badge ${e.results_published ? 'badge-green' : 'badge-amber'}">${e.results_published ? 'Published' : 'Draft'}</span></td>
                <td class="table-actions">
                    <button type="button" class="btn btn-secondary btn-sm" data-open-marks="${e.id}" data-course-id="${e.course_id}" data-exam-title="${UI.escapeHtml(e.title)}">Marks</button>
                    ${!e.results_published ? `<button type="button" class="btn btn-success btn-sm" data-publish-exam="${e.id}">Publish</button>` : ''}
                </td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="6" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadFacultyTimetable() {
    const tbody = document.getElementById('faculty-timetable-tbody');
    try {
        const data = await Api.request('/api/timetable');
        if (!data.items.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No classes scheduled yet.</td></tr>';
            return;
        }
        tbody.innerHTML = data.items.map((s) => `
            <tr>
                <td>${UI.escapeHtml(s.day_of_week)}</td>
                <td>${UI.escapeHtml(s.start_time)} - ${UI.escapeHtml(s.end_time)}</td>
                <td><strong>${UI.escapeHtml(s.course_code)}</strong> ${UI.escapeHtml(s.course_title || '')}</td>
                <td>${UI.escapeHtml(s.classroom)}</td>
                <td>${UI.escapeHtml(s.academic_term)}</td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="5" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadFacultyNotifications() {
    const list = document.getElementById('faculty-notifications-list');
    try {
        const data = await Api.request('/api/notifications?per_page=20');
        if (!data.items.length) {
            list.innerHTML = '<div class="empty-state">No notifications yet.</div>';
            return;
        }
        list.innerHTML = data.items.map((n) => `
            <div class="notification-item ${n.is_read ? '' : 'unread'}">
                <div>
                    <strong>${UI.escapeHtml(n.title)}</strong>
                    <p style="font-size:0.86rem; color:var(--text-secondary); margin-top:0.2rem;">${UI.escapeHtml(n.message)}</p>
                    <div class="notification-meta"><span class="badge badge-blue">${UI.escapeHtml(n.category)}</span> ${UI.formatDateTime(n.created_at)}</div>
                </div>
            </div>
        `).join('');
    } catch (err) {
        list.innerHTML = `<div class="error-state">${UI.escapeHtml(err.message)}</div>`;
    }
}

function bindFacultyForms() {
    document.getElementById('students-course-filter').addEventListener('change', loadFacultyStudents);
    document.getElementById('load-att-roster-btn').addEventListener('click', loadAttendanceRoster);
    document.getElementById('close-submissions-btn').addEventListener('click', () => document.getElementById('submissions-card').classList.add('hidden'));
    document.getElementById('close-marks-btn').addEventListener('click', () => document.getElementById('record-marks-card').classList.add('hidden'));

    document.getElementById('bulk-att-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('att-msg');
        const rows = Array.from(document.querySelectorAll('#att-roster-tbody tr[data-student-id]'));
        if (!rows.length) {
            UI.setStatus(msg, 'Load a roster with enrolled students first.', 'error');
            return;
        }
        const records = rows.map((row) => ({
            student_id: Number(row.dataset.studentId),
            status: row.querySelector('[data-att-status]').value,
            remarks: row.querySelector('[data-att-remarks]').value.trim() || null
        }));
        try {
            await Api.request('/api/attendance/bulk', {
                method: 'POST',
                body: {
                    course_id: Number(document.getElementById('att-course').value),
                    date: document.getElementById('att-date').value,
                    records
                }
            });
            UI.setStatus(msg, 'Attendance saved successfully.', 'success');
            UI.toast('Attendance recorded', 'success');
            loadAttendanceRoster();
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('assignment-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('asg-msg');
        try {
            await Api.request('/api/assignments', {
                method: 'POST',
                body: {
                    course_id: Number(document.getElementById('asg-course').value),
                    title: document.getElementById('asg-title').value.trim(),
                    due_date: document.getElementById('asg-due').value,
                    max_score: Number(document.getElementById('asg-max').value) || 100,
                    description: document.getElementById('asg-desc').value.trim() || null
                }
            });
            e.target.reset();
            UI.setStatus(msg, 'Assignment published.', 'success');
            UI.toast('Assignment published', 'success');
            loadFacultyAssignments();
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('exam-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('exam-msg');
        try {
            await Api.request('/api/examinations', {
                method: 'POST',
                body: {
                    course_id: Number(document.getElementById('exam-course').value),
                    title: document.getElementById('exam-title').value.trim(),
                    exam_type: document.getElementById('exam-type').value,
                    exam_date: document.getElementById('exam-date').value,
                    start_time: document.getElementById('exam-start').value,
                    end_time: document.getElementById('exam-end').value,
                    room: document.getElementById('exam-room').value.trim() || null,
                    max_marks: Number(document.getElementById('exam-max').value) || 100
                }
            });
            e.target.reset();
            UI.setStatus(msg, 'Exam scheduled.', 'success');
            UI.toast('Examination scheduled', 'success');
            loadFacultyExams();
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('results-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('results-msg');
        try {
            await Api.request('/api/faculty/results', {
                method: 'POST',
                body: {
                    parent_level: document.getElementById('res-level').value,
                    program: document.getElementById('res-program').value,
                    title: document.getElementById('res-title').value.trim(),
                    result_link: document.getElementById('res-link').value.trim()
                }
            });
            e.target.reset();
            UI.setStatus(msg, 'Circular uploaded.', 'success');
            UI.toast('Result circular published', 'success');
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('marks-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('marks-msg');
        const examId = document.getElementById('marks-exam-id').value;
        try {
            const res = await Api.request(`/api/examinations/${examId}/results`, {
                method: 'POST',
                body: {
                    student_id: Number(document.getElementById('marks-student').value),
                    marks_obtained: Number(document.getElementById('marks-value').value),
                    remarks: document.getElementById('marks-remarks').value.trim() || null
                }
            });
            UI.setStatus(msg, `Saved! Grade: ${res.result.grade}`, 'success');
            UI.toast(`Marks saved (${res.result.grade})`, 'success');
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('fac-notif-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('fnotif-msg');
        try {
            await Api.request('/api/notifications', {
                method: 'POST',
                body: {
                    title: document.getElementById('fnotif-title').value.trim(),
                    message: document.getElementById('fnotif-message').value.trim(),
                    target_role: 'student',
                    category: 'announcement'
                }
            });
            e.target.reset();
            UI.setStatus(msg, 'Announcement sent to students.', 'success');
            loadFacultyNotifications();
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
            FacultyState.user = updated;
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

function bindFacultyActions() {
    document.body.addEventListener('click', async (e) => {
        const btn = e.target.closest('button');
        if (!btn) return;

        if (btn.dataset.viewSubs) {
            loadSubmissions(btn.dataset.viewSubs, btn.dataset.asgTitle, btn.dataset.asgMax);
        } else if (btn.dataset.deleteAsg) {
            const ok = await UI.confirm('Delete Assignment', 'Delete this assignment and all student submissions?');
            if (!ok) return;
            try {
                await Api.request(`/api/assignments/${btn.dataset.deleteAsg}`, { method: 'DELETE' });
                UI.toast('Assignment deleted', 'success');
                loadFacultyAssignments();
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (btn.dataset.gradeSub) {
            const subId = btn.dataset.gradeSub;
            const input = document.querySelector(`[data-score-input="${subId}"]`);
            if (!input || input.value === '') {
                UI.toast('Enter a score first.', 'warning');
                return;
            }
            try {
                await Api.request(`/api/submissions/${subId}/grade`, {
                    method: 'POST',
                    body: { score: Number(input.value) }
                });
                UI.toast('Submission graded', 'success');
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (btn.dataset.openMarks) {
            document.getElementById('marks-exam-id').value = btn.dataset.openMarks;
            document.getElementById('marks-heading').textContent = `Record Marks — ${btn.dataset.examTitle}`;
            document.getElementById('record-marks-card').classList.remove('hidden');
            try {
                const enr = await Api.request(`/api/courses/${btn.dataset.courseId}/enrollments`);
                const sel = document.getElementById('marks-student');
                sel.innerHTML = enr.enrollments.length
                    ? enr.enrollments.map((s) => `<option value="${s.student_id}">${UI.escapeHtml(s.registration_number)} — ${UI.escapeHtml(s.student_name)}</option>`).join('')
                    : '<option value="">No enrolled students</option>';
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (btn.dataset.publishExam) {
            const ok = await UI.confirm('Publish Results', 'Publish results so enrolled students can view their grades?', 'Publish', false);
            if (!ok) return;
            try {
                await Api.request(`/api/examinations/${btn.dataset.publishExam}/publish`, { method: 'POST' });
                UI.toast('Results published', 'success');
                loadFacultyExams();
            } catch (err) { UI.toast(err.message, 'error'); }
        }
    });
}

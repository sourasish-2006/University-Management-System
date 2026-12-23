/**
 * UniversityOS Admin ERP Dashboard Controller (XSS-safe, JWT-authenticated).
 */

const AdminState = {
    user: null,
    departments: [],
    courses: [],
    faculty: [],
    studentPage: 1,
    facultyPage: 1,
    userPage: 1
};

const VIEW_TITLES = {
    overview: 'Overview & Analytics',
    students: 'Student Management',
    faculty: 'Faculty Management',
    departments: 'Departments',
    courses: 'Course Catalog',
    timetable: 'Timetable Management',
    notifications: 'Notifications & Announcements',
    users: 'User Accounts',
    cms: 'Landing Page CMS',
    settings: 'Profile & Security Settings'
};

document.addEventListener('DOMContentLoaded', async () => {
    UI.bindSidebar();
    const user = await Auth.requireSession('admin');
    if (!user) return;
    AdminState.user = user;

    document.getElementById('current-user-label').textContent = user.full_name || user.username;
    document.getElementById('set-fullname').value = user.full_name || '';
    document.getElementById('set-email').value = user.email || '';

    document.getElementById('logout-btn').addEventListener('click', () => Auth.logout());
    bindNavigation();
    bindForms();
    bindTableActions();

    await loadReferenceData();
    await loadOverview();
    if (window.loadCMSData) window.loadCMSData();
});

function bindNavigation() {
    document.querySelectorAll('.sidebar .nav-item[data-view]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const view = btn.dataset.view;
            document.querySelectorAll('.sidebar .nav-item[data-view]').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            document.querySelectorAll('.portal-view').forEach((v) => v.classList.add('hidden'));
            document.getElementById(`view-${view}`).classList.remove('hidden');
            document.getElementById('page-title').textContent = VIEW_TITLES[view] || view;

            if (view === 'overview') loadOverview();
            if (view === 'students') loadStudents();
            if (view === 'faculty') loadFaculty();
            if (view === 'departments') loadDepartments();
            if (view === 'courses') loadCourses();
            if (view === 'timetable') loadTimetable();
            if (view === 'notifications') loadAdminNotifications();
            if (view === 'users') loadUsers();
            if (view === 'cms' && window.loadCMSData) window.loadCMSData();
        });
    });
}

async function loadReferenceData() {
    await Promise.all([loadDepartments(), loadCourses(), loadFacultyOptions()]);
}

async function loadOverview() {
    const kpiGrid = document.getElementById('admin-kpis');
    const deptBars = document.getElementById('dept-analytics-bars');
    const attBox = document.getElementById('attendance-overview');
    const gradeBox = document.getElementById('grade-overview');
    const actList = document.getElementById('recent-activity-list');

    try {
        const data = await Api.request('/api/analytics/overview');
        const t = data.totals;
        const kpis = [
            ['Students', t.students, 'Enrolled accounts'],
            ['Faculty', t.faculty, 'Teaching staff'],
            ['Courses', t.courses, `${t.enrollments} active enrollments`],
            ['Departments', t.departments, 'Academic units'],
            ['Attendance Rate', `${data.attendance.percentage}%`, `${data.attendance.total} records`],
            ['Exams', t.examinations, `${t.assignments} assignments`]
        ];
        kpiGrid.innerHTML = kpis.map(([label, value, sub]) => `
            <div class="kpi-card">
                <span class="kpi-label">${UI.escapeHtml(label)}</span>
                <span class="kpi-value">${UI.escapeHtml(value)}</span>
                <span class="kpi-sub">${UI.escapeHtml(sub)}</span>
            </div>
        `).join('');

        if (data.departments.length === 0) {
            deptBars.innerHTML = '<div class="empty-state">No departments created yet.</div>';
        } else {
            const maxVal = Math.max(1, ...data.departments.map((d) => d.students + d.courses));
            deptBars.innerHTML = data.departments.map((d) => {
                const pct = Math.round(((d.students + d.courses) / maxVal) * 100);
                return `
                    <div class="bar-row">
                        <div class="bar-row-meta">
                            <span>${UI.escapeHtml(d.name)}</span>
                            <span>${d.students} students · ${d.courses} courses</span>
                        </div>
                        <div class="progress-track"><div class="progress-fill" style="width:${pct}%"></div></div>
                    </div>
                `;
            }).join('');
        }

        attBox.innerHTML = `
            <div class="bar-row">
                <div class="bar-row-meta">
                    <span>Overall Attendance</span>
                    <span>${data.attendance.percentage}% (${data.attendance.present}P / ${data.attendance.late}L / ${data.attendance.absent}A)</span>
                </div>
                <div class="progress-track"><div class="progress-fill" style="width:${data.attendance.percentage}%"></div></div>
            </div>
        `;

        const grades = Object.entries(data.grade_distribution || {});
        if (grades.length === 0) {
            gradeBox.innerHTML = '<p style="color:var(--text-muted); font-size:0.86rem;">No examination grades recorded yet.</p>';
        } else {
            const badges = grades.map(([g, c]) => `<span class="badge badge-blue" style="margin:0.2rem;">${UI.escapeHtml(g)}: ${c}</span>`).join('');
            gradeBox.innerHTML = `<div style="font-size:0.82rem; color:var(--text-muted); margin-bottom:0.4rem;">Grade Distribution</div>${badges}`;
        }

        if (!data.recent_activities.length) {
            actList.innerHTML = '<div class="empty-state">No recent activity yet.</div>';
        } else {
            actList.innerHTML = data.recent_activities.map((a) => `
                <div class="activity-item">
                    <span><strong>${UI.escapeHtml(a.actor_username)}</strong> · <span class="badge badge-gray">${UI.escapeHtml(a.action)}</span> ${UI.escapeHtml(a.details || '')}</span>
                    <span class="activity-time">${UI.formatDateTime(a.created_at)}</span>
                </div>
            `).join('');
        }
    } catch (err) {
        kpiGrid.innerHTML = `<div class="error-state">${UI.escapeHtml(err.message)}</div>`;
    }
}

async function loadDepartments() {
    try {
        const depts = await Api.request('/api/departments');
        AdminState.departments = Array.isArray(depts) ? depts : (depts.items || []);

        const tbody = document.getElementById('dept-list');
        if (!AdminState.departments.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No departments found.</td></tr>';
        } else {
            tbody.innerHTML = AdminState.departments.map((d) => `
                <tr>
                    <td>${UI.escapeHtml(d.code || '-')}</td>
                    <td>${UI.escapeHtml(d.name)}</td>
                    <td>${UI.escapeHtml(d.head_of_department || '-')}</td>
                    <td>${d.course_count ?? 0}</td>
                    <td><button type="button" class="btn btn-danger btn-sm" data-delete-dept="${d.id}">Delete</button></td>
                </tr>
            `).join('');
        }

        const options = '<option value="">Select department...</option>' +
            AdminState.departments.map((d) => `<option value="${d.id}">${UI.escapeHtml(d.name)}</option>`).join('');
        ['course-dept', 'stu-dept', 'fac-dept'].forEach((id) => {
            const el = document.getElementById(id);
            if (el) el.innerHTML = options;
        });
    } catch (err) {
        document.getElementById('dept-list').innerHTML = `<tr><td colspan="5" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadFacultyOptions() {
    try {
        const data = await Api.request('/api/faculty?per_page=100');
        AdminState.faculty = data.items || [];
        const opts = '<option value="">Unassigned</option>' +
            AdminState.faculty.map((f) => `<option value="${f.id}">${UI.escapeHtml(f.full_name || f.username)} (${UI.escapeHtml(f.employee_id)})</option>`).join('');
        ['course-faculty', 'tt-faculty'].forEach((id) => {
            const el = document.getElementById(id);
            if (el) el.innerHTML = opts;
        });
    } catch (_err) {
        // Non-blocking for initial load
    }
}

async function loadCourses() {
    try {
        const courses = await Api.request('/api/courses');
        AdminState.courses = Array.isArray(courses) ? courses : (courses.items || []);

        const tbody = document.getElementById('course-list');
        if (!AdminState.courses.length) {
            tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No courses found.</td></tr>';
        } else {
            tbody.innerHTML = AdminState.courses.map((c) => `
                <tr>
                    <td><strong>${UI.escapeHtml(c.course_code)}</strong></td>
                    <td>${UI.escapeHtml(c.title)}</td>
                    <td>${c.credits}</td>
                    <td>${UI.escapeHtml(c.department_name || '-')}</td>
                    <td>${UI.escapeHtml(c.faculty_name || 'Unassigned')}</td>
                    <td>${c.enrolled_count ?? 0}</td>
                    <td><button type="button" class="btn btn-danger btn-sm" data-delete-course="${c.id}">Delete</button></td>
                </tr>
            `).join('');
        }

        const opts = '<option value="">Select course...</option>' +
            AdminState.courses.map((c) => `<option value="${c.id}">${UI.escapeHtml(c.course_code)} — ${UI.escapeHtml(c.title)}</option>`).join('');
        ['tt-course', 'enroll-course'].forEach((id) => {
            const el = document.getElementById(id);
            if (el) el.innerHTML = opts;
        });
    } catch (err) {
        document.getElementById('course-list').innerHTML = `<tr><td colspan="7" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadStudents(page = AdminState.studentPage) {
    AdminState.studentPage = page;
    const search = document.getElementById('student-search').value.trim();
    const tbody = document.getElementById('students-tbody');
    tbody.innerHTML = '<tr><td colspan="6" class="loading-state"><span class="spinner"></span>Loading...</td></tr>';
    try {
        const data = await Api.request(`/api/students?page=${page}&per_page=15&search=${encodeURIComponent(search)}`);
        if (!data.items.length) {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No students found.</td></tr>';
        } else {
            tbody.innerHTML = data.items.map((s) => `
                <tr>
                    <td><strong>${UI.escapeHtml(s.registration_number)}</strong></td>
                    <td>${UI.escapeHtml(s.full_name || s.username)}<br><small style="color:var(--text-muted)">${UI.escapeHtml(s.email || '')}</small></td>
                    <td>${UI.escapeHtml(s.department_name || '-')}</td>
                    <td>${UI.escapeHtml(s.program || '-')}</td>
                    <td>${s.semester}</td>
                    <td class="table-actions">
                        <button type="button" class="btn btn-secondary btn-sm" data-enroll-student="${s.id}" data-enroll-name="${UI.escapeHtml(s.full_name || s.username)}">Enroll</button>
                        <button type="button" class="btn btn-danger btn-sm" data-delete-student="${s.id}">Delete</button>
                    </td>
                </tr>
            `).join('');
        }
        UI.renderPagination(document.getElementById('students-pagination'), data.pagination, loadStudents);
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="6" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadFaculty(page = AdminState.facultyPage) {
    AdminState.facultyPage = page;
    const search = document.getElementById('faculty-search').value.trim();
    const tbody = document.getElementById('faculty-tbody');
    tbody.innerHTML = '<tr><td colspan="6" class="loading-state"><span class="spinner"></span>Loading...</td></tr>';
    try {
        const data = await Api.request(`/api/faculty?page=${page}&per_page=15&search=${encodeURIComponent(search)}`);
        if (!data.items.length) {
            tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No faculty members found.</td></tr>';
        } else {
            tbody.innerHTML = data.items.map((f) => `
                <tr>
                    <td><strong>${UI.escapeHtml(f.employee_id)}</strong></td>
                    <td>${UI.escapeHtml(f.full_name || f.username)}<br><small style="color:var(--text-muted)">${UI.escapeHtml(f.email || '')}</small></td>
                    <td>${UI.escapeHtml(f.department_name || '-')}</td>
                    <td>${UI.escapeHtml(f.designation || '-')}</td>
                    <td>${f.assigned_course_count ?? 0}</td>
                    <td><button type="button" class="btn btn-danger btn-sm" data-delete-faculty="${f.id}">Delete</button></td>
                </tr>
            `).join('');
        }
        UI.renderPagination(document.getElementById('faculty-pagination'), data.pagination, loadFaculty);
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="6" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadTimetable() {
    const tbody = document.getElementById('timetable-tbody');
    try {
        const data = await Api.request('/api/timetable');
        if (!data.items.length) {
            tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No timetable slots scheduled yet.</td></tr>';
            return;
        }
        tbody.innerHTML = data.items.map((s) => `
            <tr>
                <td>${UI.escapeHtml(s.day_of_week)}</td>
                <td>${UI.escapeHtml(s.start_time)} - ${UI.escapeHtml(s.end_time)}</td>
                <td><strong>${UI.escapeHtml(s.course_code)}</strong> ${UI.escapeHtml(s.course_title || '')}</td>
                <td>${UI.escapeHtml(s.faculty_name || 'Unassigned')}</td>
                <td>${UI.escapeHtml(s.classroom)}</td>
                <td>${UI.escapeHtml(s.academic_term)}</td>
                <td><button type="button" class="btn btn-danger btn-sm" data-delete-slot="${s.id}">Delete</button></td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="7" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

async function loadAdminNotifications() {
    const list = document.getElementById('admin-notifications-list');
    try {
        const data = await Api.request('/api/notifications?scope=all&per_page=20');
        if (!data.items.length) {
            list.innerHTML = '<div class="empty-state">No notifications published yet.</div>';
            return;
        }
        list.innerHTML = data.items.map((n) => `
            <div class="notification-item">
                <div>
                    <strong>${UI.escapeHtml(n.title)}</strong>
                    <p style="font-size:0.86rem; color:var(--text-secondary); margin-top:0.2rem;">${UI.escapeHtml(n.message)}</p>
                    <div class="notification-meta">
                        <span class="badge badge-blue">${UI.escapeHtml(n.category)}</span>
                        <span>${UI.escapeHtml(n.target_role || 'all')} · ${UI.formatDateTime(n.created_at)}</span>
                    </div>
                </div>
                <button type="button" class="btn btn-danger btn-sm" data-delete-notif="${n.id}">Delete</button>
            </div>
        `).join('');
    } catch (err) {
        list.innerHTML = `<div class="error-state">${UI.escapeHtml(err.message)}</div>`;
    }
}

async function loadUsers(page = AdminState.userPage) {
    AdminState.userPage = page;
    const search = document.getElementById('user-search').value.trim();
    const role = document.getElementById('user-role-filter').value;
    const tbody = document.getElementById('users-tbody');
    try {
        const data = await Api.request(`/api/admin/users?page=${page}&per_page=15&search=${encodeURIComponent(search)}&role=${encodeURIComponent(role)}`);
        if (!data.items.length) {
            tbody.innerHTML = '<tr><td colspan="5" class="empty-state">No users found.</td></tr>';
        } else {
            tbody.innerHTML = data.items.map((u) => `
                <tr>
                    <td><strong>${UI.escapeHtml(u.username)}</strong></td>
                    <td>${UI.escapeHtml(u.full_name || '-')}<br><small style="color:var(--text-muted)">${UI.escapeHtml(u.email || '')}</small></td>
                    <td><span class="badge badge-blue">${UI.escapeHtml(u.role)}</span></td>
                    <td><span class="badge ${u.is_active ? 'badge-green' : 'badge-red'}">${u.is_active ? 'Active' : 'Inactive'}</span></td>
                    <td class="table-actions">
                        ${u.id !== AdminState.user.id ? `<button type="button" class="btn btn-secondary btn-sm" data-toggle-user="${u.id}" data-active="${u.is_active}">${u.is_active ? 'Deactivate' : 'Activate'}</button>` : '<span style="color:var(--text-muted); font-size:0.8rem;">You</span>'}
                        ${u.id !== AdminState.user.id ? `<button type="button" class="btn btn-danger btn-sm" data-delete-user="${u.id}">Delete</button>` : ''}
                    </td>
                </tr>
            `).join('');
        }
        UI.renderPagination(document.getElementById('users-pagination'), data.pagination, loadUsers);
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="5" class="error-state">${UI.escapeHtml(err.message)}</td></tr>`;
    }
}

function bindForms() {
    document.getElementById('refresh-overview-btn').addEventListener('click', loadOverview);
    document.getElementById('student-search-btn').addEventListener('click', () => loadStudents(1));
    document.getElementById('faculty-search-btn').addEventListener('click', () => loadFaculty(1));
    document.getElementById('user-filter-btn').addEventListener('click', () => loadUsers(1));
    document.getElementById('close-enroll-modal').addEventListener('click', () => {
        document.getElementById('enroll-modal').classList.add('hidden');
    });

    document.getElementById('dept-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('dept-msg');
        try {
            await Api.request('/api/departments', {
                method: 'POST',
                body: {
                    code: document.getElementById('dept-code').value.trim() || null,
                    name: document.getElementById('dept-name').value.trim(),
                    head_of_department: document.getElementById('dept-head').value.trim() || null
                }
            });
            e.target.reset();
            UI.setStatus(msg, 'Department saved.', 'success');
            UI.toast('Department created', 'success');
            loadDepartments();
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('course-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('course-msg');
        try {
            await Api.request('/api/courses', {
                method: 'POST',
                body: {
                    course_code: document.getElementById('course-code').value.trim(),
                    title: document.getElementById('course-title').value.trim(),
                    credits: Number(document.getElementById('course-credits').value),
                    semester: Number(document.getElementById('course-semester').value) || null,
                    department_id: Number(document.getElementById('course-dept').value),
                    faculty_id: Number(document.getElementById('course-faculty').value) || null
                }
            });
            e.target.reset();
            UI.setStatus(msg, 'Course saved.', 'success');
            UI.toast('Course created', 'success');
            loadCourses();
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('student-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('stu-msg');
        try {
            await Api.request('/api/students', {
                method: 'POST',
                body: {
                    username: document.getElementById('stu-username').value.trim(),
                    password: document.getElementById('stu-password').value,
                    registration_number: document.getElementById('stu-regno').value.trim(),
                    full_name: document.getElementById('stu-fullname').value.trim() || null,
                    email: document.getElementById('stu-email').value.trim() || null,
                    department_id: Number(document.getElementById('stu-dept').value) || null,
                    program: document.getElementById('stu-program').value.trim() || null,
                    semester: Number(document.getElementById('stu-semester').value) || 1
                }
            });
            e.target.reset();
            UI.setStatus(msg, 'Student created.', 'success');
            UI.toast('Student created', 'success');
            loadStudents(1);
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('faculty-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('fac-msg');
        try {
            await Api.request('/api/faculty', {
                method: 'POST',
                body: {
                    username: document.getElementById('fac-username').value.trim(),
                    password: document.getElementById('fac-password').value,
                    employee_id: document.getElementById('fac-empid').value.trim(),
                    full_name: document.getElementById('fac-fullname').value.trim() || null,
                    email: document.getElementById('fac-email').value.trim() || null,
                    department_id: Number(document.getElementById('fac-dept').value) || null,
                    designation: document.getElementById('fac-designation').value.trim() || null,
                    office_location: document.getElementById('fac-office').value.trim() || null
                }
            });
            e.target.reset();
            UI.setStatus(msg, 'Faculty member created.', 'success');
            UI.toast('Faculty created', 'success');
            await Promise.all([loadFaculty(1), loadFacultyOptions()]);
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('timetable-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('tt-msg');
        const conflictBox = document.getElementById('tt-conflicts');
        conflictBox.classList.add('hidden');
        try {
            await Api.request('/api/timetable', {
                method: 'POST',
                body: {
                    course_id: Number(document.getElementById('tt-course').value),
                    faculty_id: Number(document.getElementById('tt-faculty').value) || null,
                    day_of_week: document.getElementById('tt-day').value,
                    start_time: document.getElementById('tt-start').value,
                    end_time: document.getElementById('tt-end').value,
                    classroom: document.getElementById('tt-room').value.trim(),
                    academic_term: document.getElementById('tt-term').value.trim()
                }
            });
            UI.setStatus(msg, 'Timetable slot added.', 'success');
            UI.toast('Timetable updated', 'success');
            loadTimetable();
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
            if (err.data && Array.isArray(err.data.conflicts)) {
                conflictBox.innerHTML = '<strong>Scheduling Conflicts:</strong><ul>' +
                    err.data.conflicts.map((c) => `<li>${UI.escapeHtml(c.course_code || 'Slot')} (${UI.escapeHtml(c.time)}, ${UI.escapeHtml(c.classroom)}): ${UI.escapeHtml((c.reasons || []).join('; '))}</li>`).join('') +
                    '</ul>';
                conflictBox.classList.remove('hidden');
            }
        }
    });

    document.getElementById('notif-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('notif-msg');
        try {
            await Api.request('/api/notifications', {
                method: 'POST',
                body: {
                    title: document.getElementById('notif-title').value.trim(),
                    target_role: document.getElementById('notif-target').value || null,
                    category: document.getElementById('notif-category').value,
                    message: document.getElementById('notif-message').value.trim()
                }
            });
            e.target.reset();
            UI.setStatus(msg, 'Notification sent.', 'success');
            UI.toast('Announcement published', 'success');
            loadAdminNotifications();
        } catch (err) {
            UI.setStatus(msg, err.message, 'error');
        }
    });

    document.getElementById('enroll-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const msg = document.getElementById('enroll-msg');
        const studentId = document.getElementById('enroll-student-id').value;
        try {
            await Api.request(`/api/students/${studentId}/enrollments`, {
                method: 'POST',
                body: {
                    course_id: Number(document.getElementById('enroll-course').value),
                    academic_term: document.getElementById('enroll-term').value.trim()
                }
            });
            UI.toast('Student enrolled', 'success');
            document.getElementById('enroll-modal').classList.add('hidden');
            UI.setStatus(msg, '', 'info');
            loadCourses();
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
            AdminState.user = updated;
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

function bindTableActions() {
    document.body.addEventListener('click', async (e) => {
        const target = e.target.closest('button');
        if (!target) return;

        if (target.dataset.deleteDept) {
            const ok = await UI.confirm('Delete Department', 'Delete this department? Departments with assigned courses cannot be deleted.');
            if (!ok) return;
            try {
                await Api.request(`/api/departments/${target.dataset.deleteDept}`, { method: 'DELETE' });
                UI.toast('Department deleted', 'success');
                loadDepartments();
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (target.dataset.deleteCourse) {
            const ok = await UI.confirm('Delete Course', 'Delete this course and its linked records?');
            if (!ok) return;
            try {
                await Api.request(`/api/courses/${target.dataset.deleteCourse}`, { method: 'DELETE' });
                UI.toast('Course deleted', 'success');
                loadCourses();
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (target.dataset.enrollStudent) {
            document.getElementById('enroll-student-id').value = target.dataset.enrollStudent;
            document.getElementById('enroll-student-label').textContent = `Student: ${target.dataset.enrollName}`;
            document.getElementById('enroll-modal').classList.remove('hidden');
        } else if (target.dataset.deleteStudent) {
            const ok = await UI.confirm('Delete Student', 'This removes the student profile and linked login account.');
            if (!ok) return;
            try {
                await Api.request(`/api/students/${target.dataset.deleteStudent}`, { method: 'DELETE' });
                UI.toast('Student deleted', 'success');
                loadStudents();
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (target.dataset.deleteFaculty) {
            const ok = await UI.confirm('Delete Faculty', 'This removes the faculty profile and linked login account.');
            if (!ok) return;
            try {
                await Api.request(`/api/faculty/${target.dataset.deleteFaculty}`, { method: 'DELETE' });
                UI.toast('Faculty deleted', 'success');
                await Promise.all([loadFaculty(), loadFacultyOptions()]);
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (target.dataset.deleteSlot) {
            const ok = await UI.confirm('Delete Timetable Slot', 'Remove this scheduled slot?');
            if (!ok) return;
            try {
                await Api.request(`/api/timetable/${target.dataset.deleteSlot}`, { method: 'DELETE' });
                UI.toast('Slot deleted', 'success');
                loadTimetable();
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (target.dataset.deleteNotif) {
            const ok = await UI.confirm('Delete Notification', 'Remove this notification?');
            if (!ok) return;
            try {
                await Api.request(`/api/notifications/${target.dataset.deleteNotif}`, { method: 'DELETE' });
                UI.toast('Notification deleted', 'success');
                loadAdminNotifications();
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (target.dataset.toggleUser) {
            const currentlyActive = target.dataset.active === 'true';
            try {
                await Api.request(`/api/admin/users/${target.dataset.toggleUser}/status`, {
                    method: 'PATCH',
                    body: { is_active: !currentlyActive }
                });
                UI.toast('User status updated', 'success');
                loadUsers();
            } catch (err) { UI.toast(err.message, 'error'); }
        } else if (target.dataset.deleteUser) {
            const ok = await UI.confirm('Delete User', 'Permanently delete this user account?');
            if (!ok) return;
            try {
                await Api.request(`/api/admin/users/${target.dataset.deleteUser}`, { method: 'DELETE' });
                UI.toast('User deleted', 'success');
                loadUsers();
            } catch (err) { UI.toast(err.message, 'error'); }
        }
    });
}

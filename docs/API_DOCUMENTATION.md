# UniversityOS — REST API Documentation

**Base URL:** `/api` (local dev: `http://127.0.0.1:5000/api`)  
**Authentication:** `Authorization: Bearer <access_token>`  
**Error Format:**
```json
{ "error": "Human-readable message", "code": "ERROR_CODE" }
```
**Pagination Format (where supported):** `?page=1&per_page=20` returns:
```json
{
  "items": [],
  "pagination": { "page": 1, "per_page": 20, "total": 0, "pages": 0, "has_next": false, "has_prev": false }
}
```

---

## 1. Health & Public Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | Service & database health check |
| `GET` | `/api/public/stats` | Public | Real DB counts (`students`, `faculty`, `courses`, `departments`) |
| `GET` | `/api/public/landing-content` | Public | Ordered CMS navigation sections and items |
| `GET` | `/api/public/results` | Public | Hierarchical UG/PG result circular PDF links |

---

## 2. Authentication & Profile

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/auth/register` | Public (5/min) | Self-register a **student** account with linked profile (rejects non-student `role` with `403`) |
| `POST` | `/api/auth/login` | Public (10/min) | Authenticate and issue JWT (`{ username, password, role? }`) |
| `POST` | `/api/login` | Public (10/min) | Backward-compatible alias of `/api/auth/login` |
| `POST` | `/api/auth/logout` | Any auth | Revoke current JWT server-side |
| `GET` | `/api/auth/me` | Any auth | Current user + linked student/faculty profile |
| `PUT/PATCH` | `/api/auth/me` | Any auth | Update own profile (`full_name`, `email`, `new_username`, password change with `current_password`) |
| `POST` | `/api/user/update` | Any auth | Backward-compatible self-update (ignores client `user_id`) |
| `POST` | `/api/auth/change-password` | Any auth (10/min) | Change password; invalidates prior sessions |
| `POST` | `/api/auth/forgot-password` | Public (5/min) | Request single-use expiring password reset token |
| `POST` | `/api/auth/reset-password` | Public (5/min) | Reset password using `{ token, new_password }` |
| `POST` | `/api/user/forgot-password` | Public | **Disabled (`410 Gone`)** for security |

**Login Example Response (`200`):**
```json
{
  "message": "Login successful",
  "access_token": "<jwt>",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": { "id": 1, "username": "admin_user", "role": "admin", "is_active": true }
}
```

---

## 3. Admin Users, Activity & Analytics

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/analytics/overview` | `admin` | Totals, attendance summary, dept breakdown, grade distribution, recent activity |
| `GET` | `/api/admin/users` | `admin` | Paginated users (`?role=&search=`) |
| `PATCH` | `/api/admin/users/:id/status` | `admin` | Activate/deactivate user (`{ is_active: bool }`) |
| `POST` | `/api/admin/users/:id/reset-password` | `admin` | Admin password reset (`{ new_password }`) |
| `DELETE` | `/api/admin/users/:id` | `admin` | Delete user (self-delete blocked) |
| `GET` | `/api/admin/activity` | `admin` | Paginated audit trail logs |

---

## 4. Departments & Courses

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/departments` | Public | List departments (optional `?search=&paginated=true`) |
| `GET` | `/api/departments/:id` | Public | Department details |
| `POST` | `/api/departments` | `admin` | Create department (`name`, optional `code`, `head_of_department`, `description`) |
| `PUT/PATCH` | `/api/departments/:id` | `admin` | Update department |
| `DELETE` | `/api/departments/:id` | `admin` | Delete department (409 if courses assigned) |
| `GET` | `/api/courses` | Public | List courses (`?search=&department_id=&faculty_id=&paginated=true`) |
| `GET` | `/api/courses/:id` | Public | Course details including prerequisites |
| `POST` | `/api/courses` | `admin` | Create course (`course_code`, `title`, `credits`, `department_id`, optional `faculty_id`, `semester`, `prerequisite_ids`) |
| `PUT/PATCH` | `/api/courses/:id` | `admin` | Update course |
| `DELETE` | `/api/courses/:id` | `admin` | Delete course |
| `GET` | `/api/courses/:id/enrollments` | `admin`, assigned `faculty` | List enrolled students for a course |

---

## 5. Students & Faculty

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/students` | `admin`, `faculty` (scoped) | Paginated student list (`?search=&department_id=`) |
| `GET` | `/api/students/:id` | `admin`, assigned `faculty`, self `student` | Student profile + enrollments |
| `POST` | `/api/students` | `admin` | Create student + user account atomically |
| `PUT/PATCH` | `/api/students/:id` | `admin` | Update student |
| `DELETE` | `/api/students/:id` | `admin` | Delete student and linked user |
| `POST` | `/api/students/:id/enrollments` | `admin` | Enroll student (`course_id`, `academic_term`) |
| `DELETE` | `/api/students/:id/enrollments/:eid` | `admin` | Remove enrollment |
| `GET` | `/api/student/dashboard` | `student` | Live GPA, attendance %, courses, upcoming deadlines & exams |
| `GET` | `/api/faculty` | `admin`, `faculty` | Paginated faculty list |
| `GET` | `/api/faculty/:id` | `admin`, `faculty` | Faculty profile + assigned courses |
| `POST` | `/api/faculty` | `admin` | Create faculty + user account atomically |
| `PUT/PATCH` | `/api/faculty/:id` | `admin` | Update faculty |
| `POST` | `/api/faculty/:id/courses` | `admin` | Assign course (`{ course_id }`) |
| `DELETE` | `/api/faculty/:id` | `admin` | Delete faculty (unassigns courses) |
| `GET` | `/api/faculty/dashboard` | `faculty` | Live courses, student count, pending submissions, exams, attendance |

---

## 6. Attendance

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/attendance` | Any auth (scoped) | Attendance history + computed `summary` (`?course_id=&student_id=&date=`) |
| `POST` | `/api/attendance` | `admin`, assigned `faculty` | Mark/update single record (`course_id`, `student_id`, `date`, `status`, `remarks?`) |
| `POST` | `/api/attendance/bulk` | `admin`, assigned `faculty` | Bulk upsert records for a course & date |
| `GET` | `/api/attendance/report` | `admin`, assigned `faculty` | Per-student attendance % report (`?course_id=`) |

---

## 7. Assignments & Submissions

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/assignments` | Any auth (scoped) | List assignments (includes `my_submission` for students) |
| `POST` | `/api/assignments` | `admin`, assigned `faculty` | Create assignment & notify enrolled students |
| `DELETE` | `/api/assignments/:id` | `admin`, assigned `faculty` | Delete assignment |
| `POST` | `/api/assignments/:id/submit` | enrolled `student` | Submit/resubmit (`content` and/or `submission_url`) |
| `GET` | `/api/assignments/:id/submissions` | `admin`, assigned `faculty` | View all student submissions |
| `POST/PATCH` | `/api/submissions/:id/grade` | `admin`, assigned `faculty` | Grade submission (`score`, `feedback?`) |

---

## 8. Examinations & Results

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/examinations` | Any auth (scoped) | List examinations |
| `POST` | `/api/examinations` | `admin`, assigned `faculty` | Schedule examination & notify enrolled students |
| `POST` | `/api/examinations/:id/publish` | `admin`, assigned `faculty` | Publish exam results & notify students |
| `GET` | `/api/examinations/:id/results` | Any auth (scoped) | List results (students see own published result only) |
| `POST` | `/api/examinations/:id/results` | `admin`, assigned `faculty` | Record marks (auto-computes letter grade & grade points) |
| `GET` | `/api/student/me/results` | `student` | Own published results, GPA, and legacy results |
| `POST` | `/api/faculty/results` | `admin`, `faculty` | Publish UG/PG circular PDF link (HTTPS URL validated) |
| `POST` | `/api/faculty/student-result` | `admin`, `faculty` | Legacy flat result insert (no auto-account creation) |
| `GET` | `/api/student/results/:reg_no` | Any auth (ownership checked) | Legacy student results (students restricted to own) |

---

## 9. Timetable, Notifications & CMS

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/timetable` | Any auth (scoped) | Weekly timetable (`?academic_term=&day_of_week=&course_id=`) |
| `POST` | `/api/timetable` | `admin` | Create slot (`409 TIMETABLE_CONFLICT` on room/faculty/course overlap) |
| `PUT/PATCH` | `/api/timetable/:id` | `admin` | Update slot with conflict check |
| `DELETE` | `/api/timetable/:id` | `admin` | Delete slot |
| `GET` | `/api/notifications` | Any auth | Role/user-scoped notifications (`scope=all` for admins) |
| `POST` | `/api/notifications` | `admin`, `faculty` | Send notification or announcement |
| `PATCH/POST` | `/api/notifications/:id/read` | Any auth | Mark notification as read |
| `DELETE` | `/api/notifications/:id` | `admin`, creator `faculty` | Delete notification |
| `POST` | `/api/admin/landing-content/section` | `admin` | Create CMS nav section |
| `DELETE` | `/api/admin/landing-content/section/:id` | `admin` | Delete CMS nav section (cascades items) |
| `POST` | `/api/admin/landing-content/item` | `admin` | Create CMS nav link (`validate_url`) |
| `DELETE` | `/api/admin/landing-content/item/:id` | `admin` | Delete CMS nav link |

**Common Error Codes:** `400 VALIDATION_ERROR`, `401 AUTH_REQUIRED/TOKEN_EXPIRED/TOKEN_REVOKED`, `403 FORBIDDEN/ROLE_MISMATCH`, `404 NOT_FOUND`, `409 CONFLICT/TIMETABLE_CONFLICT/DEPARTMENT_IN_USE`, `410 ENDPOINT_DEPRECATED`, `429 RATE_LIMITED`.

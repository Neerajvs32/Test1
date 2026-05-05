// ============================================================
//  CONFIG — change this if Flask runs on a different port
// ============================================================
const API = 'http://127.0.0.1:5000';

// ============================================================
//  CAPTCHA
// ============================================================
const captchas = { login: '', signup: '', forgot: '' };

function generateCaptcha(type) {
    const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789';
    let code = '';
    for (let i = 0; i < 5; i++) code += chars.charAt(Math.floor(Math.random() * chars.length));
    captchas[type] = code;
    document.getElementById(type + 'CaptchaText').textContent = code;
}
generateCaptcha('login');
generateCaptcha('signup');
generateCaptcha('forgot');

// ============================================================
//  PAGE NAVIGATION
// ============================================================
function showPage(pageId) {
    document.querySelectorAll('.form-page').forEach(p => p.classList.remove('active'));
    setTimeout(() => document.getElementById(pageId).classList.add('active'), 50);
    document.querySelectorAll('.error-msg').forEach(e => e.classList.remove('show'));
    document.querySelectorAll('input').forEach(i => i.classList.remove('error'));
}

function togglePass(inputId, btn) {
    const input  = document.getElementById(inputId);
    const isPass = input.type === 'password';
    input.type   = isPass ? 'text' : 'password';
    btn.innerHTML = isPass
        ? '<svg viewBox="0 0 24 24"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>'
        : '<svg viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>';
}

// ============================================================
//  HELPERS
// ============================================================
function showError(id, msg) {
    const el = document.getElementById(id);
    if (msg) el.querySelector('span').textContent = msg;
    el.classList.add('show');
}
function clearAllErrors(formId) {
    document.querySelectorAll('#' + formId + ' .error-msg').forEach(e => e.classList.remove('show'));
    document.querySelectorAll('#' + formId + ' input').forEach(i => i.classList.remove('error'));
}
function shakeForm(formId) {
    const form = document.getElementById(formId);
    form.classList.add('shake');
    setTimeout(() => form.classList.remove('shake'), 400);
}
function isValidEmail(email) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email); }
function showToast(msg) {
    document.getElementById('toastMsg').textContent = msg;
    document.getElementById('toast').classList.add('show');
    setTimeout(() => document.getElementById('toast').classList.remove('show'), 3000);
}
function escapeHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;')
        .replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}
function checkStrength(val) {
    let score = 0;
    if (val.length >= 8)          score++;
    if (/[A-Z]/.test(val))        score++;
    if (/[0-9]/.test(val))        score++;
    if (/[^A-Za-z0-9]/.test(val)) score++;
    const labels  = ['', 'Weak', 'Medium', 'Strong', 'Very Strong'];
    const classes = ['', 'weak', 'medium', 'strong', 'very-strong'];
    for (let i = 1; i <= 4; i++) {
        const bar = document.getElementById('str' + i);
        bar.className = 'strength-bar';
        if (i <= score) bar.classList.add(classes[score]);
    }
    document.getElementById('strengthLabel').textContent = val.length > 0 ? labels[score] : '';
}

// ============================================================
//  DASHBOARD — show / hide
// ============================================================
function showDashboard(adminData) {
    document.getElementById('authWrapper').style.display  = 'none';
    document.getElementById('dashboardWrapper').classList.add('active');
    document.body.style.alignItems = 'stretch';

    const displayName = adminData.full_name || adminData.email.split('@')[0];
    document.getElementById('dashName').textContent   = displayName;
    document.getElementById('dashAvatar').textContent = displayName.substring(0, 2).toUpperCase();

    if (window.innerWidth <= 768) {
        document.getElementById('menuToggle').style.display = 'flex';
    }

    // Load opportunities from DB immediately after login
    loadOpportunities();
}

function handleLogout() {
    fetch(`${API}/logout`, { method: 'POST', credentials: 'include' })
        .finally(() => {
            document.getElementById('dashboardWrapper').classList.remove('active');
            document.getElementById('authWrapper').style.display = 'flex';
            document.body.style.alignItems = '';
            showToast('Signed out successfully');
            showPage('loginPage');
            // Clear opportunity grid so next login starts fresh from DB
            document.querySelector('.opportunities-grid').innerHTML = '';
        });
}

// ============================================================
//  NAV ITEMS
// ============================================================
document.querySelectorAll('.nav-item[data-page]').forEach(item => {
    item.addEventListener('click', function () {
        const page = this.getAttribute('data-page');
        document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
        this.classList.add('active');
        document.querySelectorAll('.dash-section').forEach(s => s.classList.remove('active'));

        const map = {
            dashboard:    ['dashboardSection',    'Dashboard'],
            learner:      ['learnerSection',       'Learner Management'],
            verifier:     ['verifierSection',      'Verifier Management'],
            collaborator: ['collaboratorSection',  'Collaborator Management'],
            opportunity:  ['opportunitySection',   'Opportunity Management'],
            reports:      ['reportsSection',       'Reports and Analytics'],
        };
        if (map[page]) {
            document.getElementById(map[page][0]).classList.add('active');
            document.getElementById('pageTitle').textContent = map[page][1];
        }

        // Reload opportunities whenever the tab is opened
        if (page === 'opportunity') loadOpportunities();
    });
});

// ============================================================
//  TABS / CHART
// ============================================================
function changeChartPeriod(period) {
    document.querySelectorAll('.tabs .tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.textContent.toLowerCase() === period);
    });
    const chartData = {
        daily:     'M0,120 Q50,110 100,90 T200,70 T300,50 T400,40',
        weekly:    'M0,110 Q50,95 100,85 T200,65 T300,45 T400,35',
        monthly:   'M0,100 Q50,85 100,75 T200,55 T300,40 T400,30',
        quarterly: 'M0,90 Q50,75 100,65 T200,50 T300,35 T400,25',
        yearly:    'M0,80 Q50,65 100,55 T200,40 T300,30 T400,20',
    };
    document.getElementById('linePath').setAttribute('d', chartData[period]);
    document.getElementById('lineArea').setAttribute('d', chartData[period] + ' L400,150 L0,150 Z');
}

// ============================================================
//  NOTIFICATIONS
// ============================================================
function toggleNotifications() {
    document.getElementById('notificationDropdown').classList.toggle('active');
}
function markAllRead() {
    document.querySelectorAll('.notif-item.unread').forEach(i => i.classList.remove('unread'));
    showToast('All notifications marked as read');
}
document.addEventListener('click', function (e) {
    const dropdown = document.getElementById('notificationDropdown');
    const btn      = document.getElementById('notifBtn');
    if (!dropdown.contains(e.target) && !btn.contains(e.target)) {
        dropdown.classList.remove('active');
    }
});

// ============================================================
//  THEME / SEARCH
// ============================================================
function toggleTheme() {
    const html     = document.documentElement;
    const newTheme = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    html.setAttribute('data-theme', newTheme);
    const icon = document.getElementById('themeIcon');
    icon.innerHTML = newTheme === 'dark'
        ? '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>'
        : '<circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/>';
}
function openSearch()  { document.getElementById('searchContainer').classList.add('active'); document.getElementById('searchInput').focus(); }
function closeSearch() { document.getElementById('searchContainer').classList.remove('active'); }
document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
        closeSearch(); closeCourseModal(); closeOpportunityModal();
        closeOpportunityDetailsModal(); closeCollaboratorCoursesModal();
        closeQuickAddModal(); closeBulkUploadModal();
        closeQuickAddVerifierModal(); closeBulkUploadVerifierModal();
        closeVerifierDetailsModal(); closeEditModal();
    }
});
document.getElementById('searchContainer').addEventListener('click', function (e) {
    if (e.target === this) closeSearch();
});

// ============================================================
//  COURSE MODAL
// ============================================================
function openCourseDetails(courseName, stats) {
    document.getElementById('modalCourseTitle').textContent  = courseName;
    document.getElementById('modalEnrolled').textContent     = stats.enrolled;
    document.getElementById('modalCompleted').textContent    = stats.completed;
    document.getElementById('modalInProgress').textContent   = stats.inProgress;
    document.getElementById('modalHalfDone').textContent     = stats.halfDone;
    document.getElementById('courseModal').classList.add('active');
}
function closeCourseModal() { document.getElementById('courseModal').classList.remove('active'); }
document.getElementById('courseModal').addEventListener('click', function (e) { if (e.target === this) closeCourseModal(); });

// ============================================================
//  OPPORTUNITY DETAILS MODAL  (read-only view)
// ============================================================
function openOpportunityDetails(title, details) {
    document.getElementById('opportunityDetailTitle').textContent    = title;
    document.getElementById('opportunityDetailDuration').textContent = details.duration;
    document.getElementById('opportunityDetailStartDate').textContent= details.startDate || details.start_date;
    document.getElementById('opportunityDetailApplicants').textContent = details.applicants !== undefined ? details.applicants : (details.max_applicants || '—');
    document.getElementById('opportunityDetailDescription').textContent = details.description;
    document.getElementById('opportunityDetailFuture').textContent   = details.futureOpportunities || details.future_opportunities;
    document.getElementById('opportunityDetailPrereqs').textContent  = details.prerequisites || '';

    const skillsContainer = document.getElementById('opportunityDetailSkills');
    skillsContainer.innerHTML = '';
    const skillList = Array.isArray(details.skills)
        ? details.skills
        : (details.skills || '').split(',').map(s => s.trim()).filter(Boolean);
    skillList.forEach(skill => {
        const tag = document.createElement('span');
        tag.className   = 'skill-tag';
        tag.textContent = skill;
        skillsContainer.appendChild(tag);
    });

    document.getElementById('opportunityDetailsModal').classList.add('active');
}
function closeOpportunityDetailsModal() { document.getElementById('opportunityDetailsModal').classList.remove('active'); }
document.getElementById('opportunityDetailsModal').addEventListener('click', function (e) { if (e.target === this) closeOpportunityDetailsModal(); });

// ============================================================
//  COLLABORATOR MODAL
// ============================================================
function openCollaboratorCourses(name, role) {
    document.getElementById('collaboratorName').textContent = name + "'s Submitted Courses";
    document.getElementById('collaboratorRole').textContent = 'Role: ' + role;
    document.getElementById('collaboratorCoursesModal').classList.add('active');
}
function closeCollaboratorCoursesModal() { document.getElementById('collaboratorCoursesModal').classList.remove('active'); }
function approveCourse(courseName) { showToast(courseName + ' has been approved!'); }
function rejectCourse(courseName)  { showToast(courseName + ' has been rejected.'); }
document.getElementById('collaboratorCoursesModal').addEventListener('click', function (e) { if (e.target === this) closeCollaboratorCoursesModal(); });

// ============================================================
//  VERIFIER DETAILS MODAL
// ============================================================
function openVerifierDetails(name, stats) {
    document.getElementById('verifierName').textContent          = name;
    document.getElementById('verifierTotalStudents').textContent = stats.totalStudents;
    document.getElementById('verifierCertified').textContent     = stats.certified;
    document.getElementById('verifierInProgress').textContent    = stats.inProgress;

    const container = document.getElementById('subjectsContainer');
    container.innerHTML = '';
    stats.subjects.forEach(subject => {
        const div = document.createElement('div');
        div.className = 'subject-item';
        div.innerHTML = `<span class="subject-name">${subject.name}</span><span class="subject-students">${subject.students} students</span>`;
        container.appendChild(div);
    });

    document.getElementById('verifierDetailsModal').classList.add('active');
}
function closeVerifierDetailsModal() { document.getElementById('verifierDetailsModal').classList.remove('active'); }
document.getElementById('verifierDetailsModal').addEventListener('click', function (e) { if (e.target === this) closeVerifierDetailsModal(); });

// ============================================================
//  STUDENT / VERIFIER FILTERS
// ============================================================
function filterStudents() {
    const statusFilter = document.getElementById('statusFilter').value;
    document.querySelectorAll('#studentsTableBody tr').forEach(row => {
        row.style.display = (statusFilter === 'all' || row.getAttribute('data-status') === statusFilter) ? '' : 'none';
    });
}
function filterVerifiers() {
    const statusFilter = document.getElementById('verifierStatusFilter').value;
    document.querySelectorAll('#verifiersTableBody tr').forEach(row => {
        row.style.display = (statusFilter === 'all' || row.getAttribute('data-status') === statusFilter) ? '' : 'none';
    });
}

// ============================================================
//  QUICK ADD / BULK UPLOAD — STUDENT
// ============================================================
function openQuickAddModal()  { document.getElementById('quickAddModal').classList.add('active'); }
function closeQuickAddModal() { document.getElementById('quickAddModal').classList.remove('active'); }
document.getElementById('quickAddModal').addEventListener('click', function (e) { if (e.target === this) closeQuickAddModal(); });
document.getElementById('quickAddForm').addEventListener('submit', function (e) {
    e.preventDefault();
    showToast('Student added successfully! Email invitation sent.');
    closeQuickAddModal(); this.reset();
});

function openBulkUploadModal()  { document.getElementById('bulkUploadModal').classList.add('active'); }
function closeBulkUploadModal() { document.getElementById('bulkUploadModal').classList.remove('active'); }
document.getElementById('bulkUploadModal').addEventListener('click', function (e) { if (e.target === this) closeBulkUploadModal(); });
document.getElementById('bulkUploadForm').addEventListener('submit', function (e) {
    e.preventDefault();
    if (!document.getElementById('csvFileInput').files.length) { showToast('Please select a CSV file'); return; }
    showToast('Students uploaded successfully!');
    closeBulkUploadModal(); this.reset();
    document.getElementById('fileName').textContent = '';
});
function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) document.getElementById('fileName').textContent = '✓ Selected: ' + file.name;
}
function downloadSampleCSV() {
    const csv  = 'First Name,Last Name,Email\nJohn,Doe,john.doe@example.com';
    const blob = new Blob([csv], { type: 'text/csv' });
    const url  = window.URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href = url; a.download = 'sample_students.csv'; a.click();
    window.URL.revokeObjectURL(url);
}

// ============================================================
//  QUICK ADD / BULK UPLOAD — VERIFIER
// ============================================================
function openQuickAddVerifierModal()  { document.getElementById('quickAddVerifierModal').classList.add('active'); }
function closeQuickAddVerifierModal() { document.getElementById('quickAddVerifierModal').classList.remove('active'); }
document.getElementById('quickAddVerifierModal').addEventListener('click', function (e) { if (e.target === this) closeQuickAddVerifierModal(); });
document.getElementById('quickAddVerifierForm').addEventListener('submit', function (e) {
    e.preventDefault();
    showToast('Verifier added successfully!');
    closeQuickAddVerifierModal(); this.reset();
});

function openBulkUploadVerifierModal()  { document.getElementById('bulkUploadVerifierModal').classList.add('active'); }
function closeBulkUploadVerifierModal() { document.getElementById('bulkUploadVerifierModal').classList.remove('active'); }
document.getElementById('bulkUploadVerifierModal').addEventListener('click', function (e) { if (e.target === this) closeBulkUploadVerifierModal(); });
document.getElementById('bulkUploadVerifierForm').addEventListener('submit', function (e) {
    e.preventDefault();
    if (!document.getElementById('csvVerifierFileInput').files.length) { showToast('Please select a CSV file'); return; }
    showToast('Verifiers uploaded successfully!');
    closeBulkUploadVerifierModal(); this.reset();
    document.getElementById('verifierFileName').textContent = '';
});
function handleVerifierFileSelect(event) {
    const file = event.target.files[0];
    if (file) document.getElementById('verifierFileName').textContent = '✓ Selected: ' + file.name;
}
function downloadSampleVerifierCSV() {
    const csv  = 'First Name,Last Name,Email,Subject\nDr. John,Doe,john.doe@qf.edu.qa,Mathematics';
    const blob = new Blob([csv], { type: 'text/csv' });
    const url  = window.URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href = url; a.download = 'sample_verifiers.csv'; a.click();
    window.URL.revokeObjectURL(url);
}

// ============================================================
//  OPPORTUNITIES — API CALLS
// ============================================================

// ── Load all from DB and render ──────────────────────────────
async function loadOpportunities() {
    const grid = document.querySelector('.opportunities-grid');
    grid.innerHTML = '<p style="color:var(--qf-text-light);padding:20px;">Loading...</p>';

    try {
        const res  = await fetch(`${API}/opportunities`, { credentials: 'include' });
        const data = await res.json();

        grid.innerHTML = '';

        if (!res.ok) { grid.innerHTML = `<p style="color:var(--qf-red);padding:20px;">${data.error || 'Failed to load.'}</p>`; return; }

        if (!data.length) {
            grid.innerHTML = `
                <div style="grid-column:1/-1;text-align:center;padding:60px 20px;color:var(--qf-text-light);">
                    <svg viewBox="0 0 24 24" style="width:48px;height:48px;stroke:var(--qf-text-light);fill:none;stroke-width:1.5;margin-bottom:12px;display:block;margin-inline:auto;">
                        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>
                    </svg>
                    <p style="font-size:16px;font-weight:600;">No opportunities yet</p>
                    <p style="font-size:13px;margin-top:6px;">Click "Add New Opportunity" to create your first one.</p>
                </div>`;
            return;
        }

        data.forEach(opp => grid.appendChild(buildCard(opp)));

    } catch (err) {
        grid.innerHTML = '<p style="color:var(--qf-red);padding:20px;">Could not connect to server. Make sure Flask is running.</p>';
    }
}

// ── Build a card element from an opportunity object ──────────
function buildCard(opp) {
    const card = document.createElement('div');
    card.className    = 'opportunity-card';
    card.dataset.id   = opp.id;

    const skillList = (opp.skills || '').split(',').map(s => s.trim()).filter(Boolean);
    const skillTags = skillList.map(s => `<span class="skill-tag">${escapeHtml(s)}</span>`).join('');

    card.innerHTML = `
        <div class="opportunity-card-header">
            <h5>${escapeHtml(opp.name)}</h5>
            <div class="opportunity-meta">
                <span>
                    <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                    ${escapeHtml(opp.duration)}
                </span>
                <span>
                    <svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>
                    ${escapeHtml(opp.start_date)}
                </span>
                <span style="background:var(--qf-mint-pale);padding:2px 8px;border-radius:8px;font-size:11px;font-weight:600;color:var(--qf-green-dark);">
                    ${escapeHtml(opp.category)}
                </span>
            </div>
        </div>
        <p class="opportunity-description">${escapeHtml(opp.description)}</p>
        <div class="opportunity-skills">
            <div class="opportunity-skills-label">Skills You'll Gain</div>
            <div class="skills-tags">${skillTags}</div>
        </div>
        <div class="opportunity-footer" style="display:flex;justify-content:space-between;align-items:center;padding-top:16px;border-top:1px solid var(--qf-border);flex-wrap:wrap;gap:8px;">
            <span class="applicants-count">${opp.max_applicants ? opp.max_applicants + ' max applicants' : 'Open'}</span>
            <div style="display:flex;gap:8px;">
                <button class="view-course-btn" style="width:auto;padding:8px 14px;" onclick="handleViewDetails(${opp.id})">View Details</button>
                <button class="view-course-btn" style="width:auto;padding:8px 14px;background:var(--qf-green-dark);" onclick="handleEdit(${opp.id})">Edit</button>
                <button class="view-course-btn" style="width:auto;padding:8px 14px;background:var(--qf-red);" onclick="handleDelete(${opp.id})">Delete</button>
            </div>
        </div>`;

    return card;
}

// ── View Details ─────────────────────────────────────────────
async function handleViewDetails(id) {
    try {
        const res = await fetch(`${API}/opportunities/${id}`, { credentials: 'include' });
        const opp = await res.json();
        if (!res.ok) { showToast(opp.error || 'Error loading details.'); return; }
        openOpportunityDetails(opp.name, opp);
    } catch { showToast('Could not connect to server.'); }
}

// ── Delete ────────────────────────────────────────────────────
async function handleDelete(id) {
    if (!confirm('Are you sure you want to permanently delete this opportunity?')) return;

    try {
        const res  = await fetch(`${API}/opportunities/${id}`, { method: 'DELETE', credentials: 'include' });
        const data = await res.json();

        if (!res.ok) { showToast(data.error || 'Delete failed.'); return; }

        // Remove card from DOM immediately — no page refresh needed
        const card = document.querySelector(`.opportunity-card[data-id="${id}"]`);
        if (card) card.remove();

        // Show empty state if no cards left
        const grid = document.querySelector('.opportunities-grid');
        if (!grid.querySelector('.opportunity-card')) {
            grid.innerHTML = `
                <div style="grid-column:1/-1;text-align:center;padding:60px 20px;color:var(--qf-text-light);">
                    <p style="font-size:16px;font-weight:600;">No opportunities yet</p>
                    <p style="font-size:13px;margin-top:6px;">Click "Add New Opportunity" to create your first one.</p>
                </div>`;
        }

        showToast('Opportunity deleted successfully.');
    } catch { showToast('Could not connect to server.'); }
}

// ============================================================
//  ADD OPPORTUNITY MODAL
// ============================================================
function openOpportunityModal() {
    // Make sure we are in "create" mode
    document.getElementById('opportunityForm').dataset.editId = '';
    document.querySelector('#opportunityModal .modal-header h3').textContent = 'Add New Opportunity';
    document.getElementById('opportunityForm').reset();
    document.getElementById('opportunityModal').classList.add('active');
}
function closeOpportunityModal() { document.getElementById('opportunityModal').classList.remove('active'); }
document.getElementById('opportunityModal').addEventListener('click', function (e) { if (e.target === this) closeOpportunityModal(); });

document.getElementById('opportunityForm').addEventListener('submit', async function (e) {
    e.preventDefault();

    const name                 = document.getElementById('oppName').value.trim();
    const duration             = document.getElementById('oppDuration').value.trim();
    const start_date           = document.getElementById('oppStartDate').value;
    const description          = document.getElementById('oppDescription').value.trim();
    const skills               = document.getElementById('oppSkills').value.trim();
    const categoryRaw          = document.getElementById('oppCategory').value;
    const future_opportunities = document.getElementById('oppFuture').value.trim();
    const max_applicants       = document.getElementById('oppMaxApplicants').value.trim();

    // Map the <select> values to the exact strings the backend expects
    const categoryMap = {
        technology: 'Technology',
        business:   'Business',
        design:     'Design',
        marketing:  'Marketing',
        data:       'Data Science',
        other:      'Other',
    };
    const category = categoryMap[categoryRaw] || categoryRaw;

    if (!name || !duration || !start_date || !description || !skills || !category || !future_opportunities) {
        showToast('Please fill all required fields.');
        return;
    }

    const payload = { name, duration, start_date, description, skills, category, future_opportunities };
    if (max_applicants) payload.max_applicants = parseInt(max_applicants, 10);

    const editId  = this.dataset.editId;
    const isEdit  = !!editId;
    const url     = isEdit ? `${API}/opportunities/${editId}` : `${API}/opportunities`;
    const method  = isEdit ? 'PUT' : 'POST';

    try {
        const res  = await fetch(url, {
            method,
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        const data = await res.json();

        if (!res.ok) { showToast(data.error || 'Failed to save.'); return; }

        closeOpportunityModal();
        this.reset();
        this.dataset.editId = '';

        if (isEdit) {
            // Replace the existing card immediately
            const oldCard = document.querySelector(`.opportunity-card[data-id="${editId}"]`);
            if (oldCard) oldCard.replaceWith(buildCard(data.opportunity));
            showToast('Opportunity updated successfully!');
        } else {
            // Prepend new card to grid immediately
            const grid     = document.querySelector('.opportunities-grid');
            const empty    = grid.querySelector('div[style]');
            if (empty) empty.remove();
            grid.prepend(buildCard(data.opportunity));
            showToast('Opportunity created successfully!');
        }
    } catch { showToast('Could not connect to server.'); }
});

// ============================================================
//  EDIT — pre-fill the same modal
// ============================================================
async function handleEdit(id) {
    try {
        const res = await fetch(`${API}/opportunities/${id}`, { credentials: 'include' });
        const opp = await res.json();
        if (!res.ok) { showToast(opp.error || 'Error loading opportunity.'); return; }

        // Switch modal to edit mode
        document.querySelector('#opportunityModal .modal-header h3').textContent = 'Edit Opportunity';
        document.getElementById('opportunityForm').dataset.editId = id;

        // Pre-fill all fields
        document.getElementById('oppName').value         = opp.name;
        document.getElementById('oppDuration').value     = opp.duration;
        document.getElementById('oppStartDate').value    = opp.start_date;
        document.getElementById('oppDescription').value  = opp.description;
        document.getElementById('oppSkills').value       = opp.skills;
        document.getElementById('oppFuture').value       = opp.future_opportunities;
        document.getElementById('oppMaxApplicants').value= opp.max_applicants || '';

        // Map backend category string → select value
        const reverseMap = {
            'Technology':  'technology',
            'Business':    'business',
            'Design':      'design',
            'Marketing':   'marketing',
            'Data Science':'data',
            'Other':       'other',
        };
        document.getElementById('oppCategory').value = reverseMap[opp.category] || 'other';

        document.getElementById('opportunityModal').classList.add('active');
    } catch { showToast('Could not connect to server.'); }
}

// ── Close edit modal helper (same modal, just aliased) ──────
function closeEditModal() { closeOpportunityModal(); }

// ============================================================
//  AUTH — LOGIN
// ============================================================
document.getElementById('loginForm').addEventListener('submit', async function (e) {
    e.preventDefault();
    clearAllErrors('loginForm');

    const email       = document.getElementById('loginEmail').value.trim();
    const password    = document.getElementById('loginPassword').value.trim();
    const captchaInput= document.getElementById('loginCaptchaInput').value.trim();
    const rememberMe  = document.querySelector('#loginForm .remember-me input').checked;

    let valid = true;
    if (!email || !isValidEmail(email))   { showError('loginEmailErr', 'Please enter a valid email address'); document.getElementById('loginEmail').classList.add('error'); valid = false; }
    if (!password)                         { showError('loginPasswordErr', 'Please enter your password');       document.getElementById('loginPassword').classList.add('error'); valid = false; }
    if (!captchaInput)                     { showError('loginCaptchaErr', 'Please enter the captcha code'); valid = false; }
    else if (captchaInput !== captchas.login) { showError('loginCaptchaErr', 'Captcha does not match. Please try again.'); valid = false; generateCaptcha('login'); }

    if (!valid) { shakeForm('loginForm'); return; }

    try {
        const res  = await fetch(`${API}/login`, {
            method:      'POST',
            credentials: 'include',
            headers:     { 'Content-Type': 'application/json' },
            body:        JSON.stringify({ email, password, remember_me: rememberMe }),
        });
        const data = await res.json();

        if (!res.ok) {
            showError('loginPasswordErr', data.error || 'Invalid email or password.');
            document.getElementById('loginPassword').classList.add('error');
            shakeForm('loginForm');
            generateCaptcha('login');
            return;
        }

        showToast('Login successful! Redirecting...');
        setTimeout(() => showDashboard(data.admin), 1200);
        generateCaptcha('login');
        this.reset();

    } catch {
        showError('loginPasswordErr', 'Could not connect to server. Is Flask running?');
        shakeForm('loginForm');
    }
});

// ============================================================
//  AUTH — SIGNUP
// ============================================================
document.getElementById('signupForm').addEventListener('submit', async function (e) {
    e.preventDefault();
    clearAllErrors('signupForm');

    const full_name        = document.getElementById('signupName').value.trim();
    const email            = document.getElementById('signupEmail').value.trim();
    const password         = document.getElementById('signupPassword').value.trim();
    const confirm_password = document.getElementById('signupConfirmPassword').value.trim();
    const captchaInput     = document.getElementById('signupCaptchaInput').value.trim();

    let valid = true;
    if (!full_name)                         { showError('signupNameErr', 'Please enter your full name'); document.getElementById('signupName').classList.add('error'); valid = false; }
    if (!email || !isValidEmail(email))     { showError('signupEmailErr', 'Please enter a valid email address'); document.getElementById('signupEmail').classList.add('error'); valid = false; }
    if (!password || password.length < 8)  { showError('signupPasswordErr', 'Password must be at least 8 characters'); document.getElementById('signupPassword').classList.add('error'); valid = false; }
    if (password !== confirm_password)      { showError('signupConfirmPasswordErr', 'Passwords do not match'); document.getElementById('signupConfirmPassword').classList.add('error'); valid = false; }
    if (!captchaInput)                      { showError('signupCaptchaErr', 'Please enter the captcha code'); valid = false; }
    else if (captchaInput !== captchas.signup) { showError('signupCaptchaErr', 'Captcha does not match.'); valid = false; generateCaptcha('signup'); }

    if (!valid) { shakeForm('signupForm'); return; }

    try {
        const res  = await fetch(`${API}/signup`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ full_name, email, password, confirm_password }),
        });
        const data = await res.json();

        if (!res.ok) {
            // Show duplicate email error on the email field
            showError('signupEmailErr', data.error || 'Signup failed.');
            document.getElementById('signupEmail').classList.add('error');
            shakeForm('signupForm');
            generateCaptcha('signup');
            return;
        }

        showToast('Account created successfully!');
        generateCaptcha('signup');
        this.reset();
        checkStrength('');
        setTimeout(() => showPage('loginPage'), 1500);

    } catch {
        showError('signupEmailErr', 'Could not connect to server. Is Flask running?');
        shakeForm('signupForm');
    }
});

// ============================================================
//  AUTH — FORGOT PASSWORD
// ============================================================
document.getElementById('forgotForm').addEventListener('submit', async function (e) {
    e.preventDefault();
    clearAllErrors('forgotForm');

    const email        = document.getElementById('forgotEmail').value.trim();
    const captchaInput = document.getElementById('forgotCaptchaInput').value.trim();

    let valid = true;
    if (!email || !isValidEmail(email)) { showError('forgotEmailErr', 'Please enter a valid email address'); document.getElementById('forgotEmail').classList.add('error'); valid = false; }
    if (!captchaInput)                  { showError('forgotCaptchaErr', 'Please enter the captcha code'); valid = false; }
    else if (captchaInput !== captchas.forgot) { showError('forgotCaptchaErr', 'Captcha does not match.'); valid = false; generateCaptcha('forgot'); }

    if (!valid) { shakeForm('forgotForm'); return; }

    try {
        const res  = await fetch(`${API}/forgot-password`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ email }),
        });
        const data = await res.json();

        // Always show the same success message regardless of whether email exists
        showToast(data.message || 'If this email is registered you will receive a reset link.');
        generateCaptcha('forgot');
        this.reset();

    } catch {
        // Still show the generic message even on network error — privacy protection
        showToast('If this email is registered you will receive a reset link.');
    }
});

// ============================================================
//  CLEAR ERRORS ON INPUT
// ============================================================
document.querySelectorAll('input').forEach(input => {
    input.addEventListener('input', function () {
        this.classList.remove('error');
        const err = this.closest('.form-group')?.querySelector('.error-msg');
        if (err) err.classList.remove('show');
    });
});

// ============================================================
//  RESPONSIVE SIDEBAR
// ============================================================
window.addEventListener('resize', () => {
    const toggle = document.getElementById('menuToggle');
    if (toggle) toggle.style.display = window.innerWidth <= 768 ? 'flex' : 'none';
});
(() => {
    const API = "/api/v1";
    const $ = (selector, parent = document) => parent.querySelector(selector);
    const make = (tag, className, text) => {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined && text !== null) node.textContent = String(text);
        return node;
    };
    const localDate = () => {
        const now = new Date();
        return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
    };
    const tell = (node, message, kind = "info") => {
        if (!node) return;
        node.textContent = message;
        node.className = `alert alert-${kind}`;
    };

    async function api(path, options = {}) {
        const headers = { Accept: "application/json", ...(options.headers || {}) };
        const token = sessionStorage.getItem("careease-token");
        if (token) headers.Authorization = `Bearer ${token}`;
        let body = options.body;
        if (body && typeof body !== "string") {
            headers["Content-Type"] = "application/json";
            body = JSON.stringify(body);
        }
        const response = await fetch(`${API}${path}`, { ...options, headers, body });
        const data = response.status === 204 ? null : await response.json().catch(() => null);
        if (!response.ok) {
            const detail = data?.detail;
            throw new Error(typeof detail === "string" ? detail : `Request failed (${response.status}).`);
        }
        return data;
    }

    function section(title, description) {
        const wrap = make("section", "card border-0 shadow-sm");
        const content = make("div", "card-body p-4");
        content.append(make("h2", "h4 mb-1", title));
        if (description) content.append(make("p", "text-secondary mb-3", description));
        wrap.append(content);
        return { wrap, content };
    }

    function dashboardSections(root, items) {
        const layout = make("div", "dashboard-layout");
        const navigation = make("nav", "dashboard-tabs");
        navigation.setAttribute("aria-label", "Dashboard sections");
        navigation.setAttribute("role", "tablist");
        const content = make("div", "dashboard-panels");
        const panels = {};
        items.forEach((item, index) => {
            const button = make("button", `dashboard-tab${index === 0 ? " active" : ""}`);
            button.type = "button"; button.id = `dashboard-tab-${item.id}`; button.setAttribute("role", "tab"); button.setAttribute("aria-controls", `dashboard-panel-${item.id}`); button.setAttribute("aria-selected", index === 0 ? "true" : "false");
            button.append(make("span", "dashboard-tab-mark", item.mark || "•"), make("span", "dashboard-tab-label", item.label));
            const panel = make("section", `dashboard-panel${index === 0 ? " active" : ""}`);
            panel.id = `dashboard-panel-${item.id}`; panel.setAttribute("role", "tabpanel"); panel.setAttribute("aria-labelledby", button.id); panel.setAttribute("aria-label", item.title); panel.hidden = index !== 0;
            const heading = make("header", "panel-heading");
            heading.append(make("div", "panel-kicker", item.kicker || "CAREEASE"), make("h2", "", item.title));
            if (item.description) heading.append(make("p", "", item.description));
            panel.append(heading); panels[item.id] = panel;
            button.addEventListener("click", () => {
                navigation.querySelectorAll(".dashboard-tab").forEach((tab) => { tab.classList.remove("active"); tab.setAttribute("aria-selected", "false"); });
                content.querySelectorAll(".dashboard-panel").forEach((sectionPanel) => { sectionPanel.classList.remove("active"); sectionPanel.hidden = true; });
                button.classList.add("active"); button.setAttribute("aria-selected", "true"); panel.classList.add("active"); panel.hidden = false;
            });
            navigation.append(button); content.append(panel);
        });
        layout.append(navigation, content); root.append(layout);
        return panels;
    }

    function appointmentList(parent, appointments, allowCancel = false, afterChange = null, cancelReason = "Cancelled by patient", allowReschedule = false) {
        if (!appointments.length) {
            parent.append(make("p", "text-secondary mb-0", "No appointments to show."));
            return;
        }
        const list = make("div", "vstack gap-2");
        for (const item of appointments) {
            const row = make("div", "border rounded-3 p-3 d-flex flex-wrap justify-content-between align-items-center gap-2");
            const info = make("div");
            info.append(make("div", "fw-semibold", `${item.appointment_date} at ${String(item.start_time).slice(0, 5)}`));
            info.append(make("div", "small text-secondary", `Appointment #${item.id} · ${item.status}`));
            row.append(info);
            if (allowCancel && ["pending", "confirmed"].includes(item.status)) {
                const button = make("button", "btn btn-sm btn-outline-danger", "Cancel");
                button.type = "button";
                button.addEventListener("click", async () => {
                    button.disabled = true;
                    try {
                        await api(`/appointments/${item.id}/cancel`, { method: "PATCH", body: { cancellation_reason: cancelReason } });
                        if (afterChange) await afterChange();
                    } catch (error) { alert(error.message); button.disabled = false; }
                });
                row.append(button);
            }
            if (allowReschedule && ["pending", "confirmed"].includes(item.status)) {
                const change = make("button", "btn btn-sm btn-outline-primary", "Reschedule"); change.type = "button";
                const editor = make("div", "w-100 mt-2"); editor.hidden = true;
                const date = make("input", "form-control form-control-sm"); date.type = "date"; date.min = localDate();
                const find = make("button", "btn btn-sm btn-outline-primary mt-2", "Find times"); find.type = "button";
                const choices = make("div", "d-flex flex-wrap gap-2 mt-2");
                change.addEventListener("click", () => { editor.hidden = !editor.hidden; });
                find.addEventListener("click", async () => {
                    choices.replaceChildren(); if (!date.value) return;
                    try {
                        const available = await api(`/doctors/${item.doctor_id}/availability?appointment_date=${encodeURIComponent(date.value)}`);
                        for (const slot of available.slots) {
                            const option = make("button", "btn btn-sm btn-light border", String(slot.start_time).slice(0, 5)); option.type = "button";
                            option.addEventListener("click", async () => { option.disabled = true; try { await api(`/appointments/${item.id}/reschedule`, { method: "PUT", body: { appointment_date: date.value, start_time: slot.start_time } }); if (afterChange) await afterChange(); } catch (error) { alert(error.message); option.disabled = false; } }); choices.append(option);
                        }
                        if (!available.slots.length) choices.append(make("span", "small text-secondary", "No available times."));
                    } catch (error) { choices.append(make("span", "small text-danger", error.message)); }
                });
                editor.append(date, find, choices); row.append(change, editor);
            }
            list.append(row);
        }
        parent.append(list);
    }

    async function loadPatientDashboard(root) {
        const profile = await api("/patients/me");
        const dashboard = await api("/dashboard/patient");
        const panels = dashboardSections(root, [
            { id: "visits", label: "Appointments", title: "Appointments & visits", description: "Book a visit, manage upcoming appointments, and review your history.", mark: "▦" },
            { id: "queue", label: "Queue", title: "Queue status", description: "Follow today's check-in and queue progress.", mark: "↗" },
            { id: "profile", label: "My profile", title: "Patient profile", description: "Keep your contact and emergency details up to date.", mark: "○" },
        ]);
        const visitPanels = dashboardSections(panels.visits, [
            { id: "book", label: "Book a visit", title: "Book an appointment", description: "Choose a doctor, date, and available time.", mark: "+" },
            { id: "upcoming", label: "Upcoming", title: "Upcoming appointments", description: "Manage or reschedule your booked visits.", mark: "▦" },
            { id: "history", label: "History", title: "Visit history", description: "Review your recent appointment records.", mark: "◷" },
        ]);

        const book = section("Book an appointment", "Select an active doctor, a date, and an available time.");
        const form = make("form", "row g-2 align-items-end");
        const doctorCol = make("div", "col-md-5");
        doctorCol.append(make("label", "form-label", "Doctor"));
        const doctorSelect = make("select", "form-select");
        doctorSelect.required = true;
        doctorSelect.append(new Option("Choose a doctor", ""));
        const doctors = await api("/doctors/");
        for (const doctor of doctors) {
            doctorSelect.append(new Option(
                `${doctor.user?.full_name || `Doctor ${doctor.id}`} · ${doctor.specialization || doctor.department?.name || "General"}`,
                doctor.id,
            ));
        }
        doctorCol.append(doctorSelect); form.append(doctorCol);

        const dateCol = make("div", "col-md-4");
        dateCol.append(make("label", "form-label", "Date"));
        const dateInput = make("input", "form-control");
        dateInput.type = "date"; dateInput.min = localDate(); dateInput.required = true;
        dateCol.append(dateInput); form.append(dateCol);

        const searchCol = make("div", "col-md-3");
        const searchButton = make("button", "btn btn-outline-primary w-100", "Find times");
        searchButton.type = "button"; searchCol.append(searchButton); form.append(searchCol);
        const slots = make("div", "d-flex flex-wrap gap-2 mt-3");
        const bookingMessage = make("p", "small text-secondary mt-2");
        book.content.append(form, slots, bookingMessage); visitPanels.book.append(book.wrap);

        searchButton.addEventListener("click", async () => {
            slots.replaceChildren(); bookingMessage.textContent = "";
            if (!doctorSelect.value || !dateInput.value) { bookingMessage.textContent = "Choose both a doctor and a date."; return; }
            searchButton.disabled = true;
            try {
                const data = await api(`/doctors/${doctorSelect.value}/availability?appointment_date=${encodeURIComponent(dateInput.value)}`);
                if (!data.slots.length) bookingMessage.textContent = "No available times for that date.";
                for (const slot of data.slots) {
                    const button = make("button", "btn btn-sm btn-light border", String(slot.start_time).slice(0, 5));
                    button.type = "button";
                    button.addEventListener("click", async () => {
                        button.disabled = true;
                        try {
                            await api("/appointments", { method: "POST", body: {
                                doctor_id: Number(doctorSelect.value), appointment_date: dateInput.value,
                                start_time: slot.start_time,
                            } });
                            bookingMessage.textContent = "Appointment booked.";
                            slots.replaceChildren(); await refreshPatient();
                        } catch (error) { bookingMessage.textContent = error.message; button.disabled = false; }
                    });
                    slots.append(button);
                }
            } catch (error) { bookingMessage.textContent = error.message; }
            finally { searchButton.disabled = false; }
        });

        const upcoming = section("Upcoming appointments", "Manage your booked visits.");
        appointmentList(upcoming.content, dashboard.upcoming_appointments, true, refreshPatient, "Cancelled by patient", true);
        visitPanels.upcoming.append(upcoming.wrap);

        const history = section("Appointment history", "Your recent appointment records.");
        const allAppointments = await api("/appointments/me?limit=100");
        appointmentList(history.content, allAppointments.filter((item) => !dashboard.upcoming_appointments.some((upcomingItem) => upcomingItem.id === item.id)));
        visitPanels.history.append(history.wrap);

        const queue = section("Today's queue tokens", "Your current check-in and queue status.");
        const tokens = await api("/queue/me");
        if (!tokens.length) queue.content.append(make("p", "text-secondary mb-0", "No queue tokens for today."));
        for (const token of tokens) {
            const item = make("div", "border rounded-3 p-3 mb-2", `Token ${token.token_number} · ${token.status}`);
            try { const position = await api(`/queue/tokens/${token.id}/position`); item.textContent += ` · ${position.people_ahead} ahead · estimated ${position.estimated_wait_minutes} min`; } catch (_) { /* terminal tokens may not have a waiting position */ }
            queue.content.append(item);
        }
        panels.queue.append(queue.wrap);

        const profileSection = section("Patient profile", "Update the profile details held by the hospital.");
        const profileForm = make("form", "row g-3");
        const fields = [
            ["date_of_birth", "Date of birth", "date"], ["gender", "Gender", "text"],
            ["blood_group", "Blood group", "text"], ["address", "Address", "text"],
            ["emergency_contact_name", "Emergency contact name", "text"],
            ["emergency_contact_phone", "Emergency contact phone", "tel"],
        ];
        const inputs = {};
        for (const [key, label, type] of fields) {
            const col = make("div", key === "address" ? "col-12" : "col-md-6");
            col.append(make("label", "form-label", label));
            const input = make("input", "form-control"); input.type = type; input.value = profile[key] || "";
            inputs[key] = input; col.append(input); profileForm.append(col);
        }
        const saveCol = make("div", "col-12");
        const saveButton = make("button", "btn btn-outline-primary", "Save profile"); saveButton.type = "submit";
        const profileMessage = make("span", "small text-secondary ms-3");
        saveCol.append(saveButton, profileMessage); profileForm.append(saveCol);
        profileSection.content.append(profileForm); panels.profile.append(profileSection.wrap);
        profileForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            const payload = {}; for (const [key, input] of Object.entries(inputs)) payload[key] = input.value || null;
            try { await api("/patients/me", { method: "PUT", body: payload }); profileMessage.textContent = "Saved."; }
            catch (error) { profileMessage.textContent = error.message; }
        });

        async function refreshPatient() {
            const updated = await api("/dashboard/patient");
            upcoming.content.replaceChildren(make("h2", "h4 mb-1", "Upcoming appointments"), make("p", "text-secondary mb-3", "Manage or reschedule your booked visits."));
            appointmentList(upcoming.content, updated.upcoming_appointments, true, refreshPatient, "Cancelled by patient", true);
        }
    }

    async function loadDoctorDashboard(root, user) {
        const [dashboard, doctors] = await Promise.all([api("/dashboard/doctor"), api("/doctors/")]);
        const doctor = doctors.find((item) => item.user_id === user.id);
        if (!doctor) throw new Error("Doctor profile not found.");
        const panels = dashboardSections(root, [
            { id: "today", label: "My clinic", title: "Clinic overview", description: "Your appointments and upcoming visits.", mark: "▦" },
            { id: "queue", label: "Live queue", title: "Today's queue", description: "Manage tokens and consultation progress. Patient names are not shown in the queue.", mark: "↗" },
            { id: "schedule", label: "My schedule", title: "Weekly schedule", description: "Your active consultation hours.", mark: "◷" },
        ]);
        const clinicPanels = dashboardSections(panels.today, [
            { id: "today-appointments", label: "Today", title: "Today's appointments", description: "Patients scheduled in your clinic today.", mark: "▦" },
            { id: "upcoming-appointments", label: "Upcoming", title: "Upcoming appointments", description: "Your next scheduled visits.", mark: "◷" },
        ]);
        const today = section("Today's appointments", "Appointments assigned to your doctor account.");
        appointmentList(today.content, dashboard.today_appointments); clinicPanels["today-appointments"].append(today.wrap);
        for (const appointment of dashboard.today_appointments) {
            try {
                const patient = await api(`/patients/${appointment.patient_id}`);
                const identity = make("p", "small text-secondary ms-3 mb-2", `Patient: ${patient.user.full_name} · ${patient.user.phone || "No phone on file"}`);
                today.content.append(identity);
            } catch (_) { /* patient details are returned only when a valid care relationship exists */ }
        }

        const queue = section("Today's queue", "Token numbers are shown without patient names.");
        const call = make("button", "btn btn-primary btn-sm mb-3", "Call next patient"); call.type = "button";
        call.addEventListener("click", async () => {
            try { await api(`/queue/doctors/${doctor.id}/call-next`, { method: "POST" }); window.location.reload(); }
            catch (error) { alert(error.message); }
        });
        queue.content.append(call);
        if (!dashboard.today_queue.length) queue.content.append(make("p", "text-secondary", "The queue is empty."));
        for (const token of dashboard.today_queue) {
            const row = make("div", "border rounded-3 p-3 mb-2 d-flex flex-wrap justify-content-between align-items-center gap-2");
            row.append(make("span", "fw-semibold", `Token ${token.token_number} · ${token.status}`));
            const next = { waiting: "called", called: "in_consultation", in_consultation: "completed", skipped: "called" }[token.status];
            if (next) {
                const button = make("button", "btn btn-sm btn-outline-primary", `Mark ${next.replaceAll("_", " ")}`);
                button.type = "button";
                button.addEventListener("click", async () => {
                    try { await api(`/queue/tokens/${token.id}/status`, { method: "PATCH", body: { status: next } }); window.location.reload(); }
                    catch (error) { alert(error.message); }
                });
                row.append(button);
            }
            queue.content.append(row);
        }
        panels.queue.append(queue.wrap);
        const upcoming = section("Upcoming appointments", "Your next scheduled visits.");
        appointmentList(upcoming.content, dashboard.upcoming_appointments); clinicPanels["upcoming-appointments"].append(upcoming.wrap);

        const scheduleSection = section("Published hours", "Schedule shown in the hospital directory and used to generate available booking slots.");
        const schedule = await api(`/doctors/${doctor.id}/schedules`);
        const weekdayNames = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
        if (!schedule.length) scheduleSection.content.append(make("p", "text-secondary", "No active weekly schedule is published."));
        for (const item of schedule) {
            const row = make("div", "schedule-row");
            row.append(make("strong", "", weekdayNames[item.day_of_week]), make("span", "", `${String(item.start_time).slice(0, 5)} – ${String(item.end_time).slice(0, 5)}`), make("small", "text-secondary", `${item.slot_duration_minutes} minute appointments`));
            scheduleSection.content.append(row);
        }
        panels.schedule.append(scheduleSection.wrap);
    }

    async function loadAdminManagement(root) {
        const adminPanels = dashboardSections(root, [
            { id: "admin-reports", label: "Reports", title: "Reports & analytics", description: "Operational performance from the hospital database.", mark: "▤" },
            { id: "admin-knowledge", label: "AI knowledge", title: "Assistant knowledge base", description: "Reviewed hospital information used for grounded answers.", mark: "✧" },
            { id: "admin-departments", label: "Departments", title: "Departments", description: "Manage hospital services.", mark: "⌂" },
            { id: "admin-doctors", label: "Doctors & schedules", title: "Doctors & schedules", description: "Manage doctor profiles and consultation hours.", mark: "＋" },
            { id: "admin-staff", label: "Staff access", title: "Staff access", description: "Manage staff accounts and roles.", mark: "○" },
        ]);
        const reports = await api("/reports/summary");
        const reportSection = section("Reports and analytics", `Appointment summary from ${reports.start_date} through ${reports.end_date}.`);
        const reportGrid = make("div", "row g-3");
        for (const [label, value] of [["Appointments", reports.total_appointments], ["Completion rate", `${reports.completion_rate_percent}%`], ["Average queue wait", reports.average_queue_wait_minutes == null ? "No data" : `${reports.average_queue_wait_minutes} min`]]) {
            const col = make("div", "col-md-4"); col.append(make("div", "bg-light rounded p-3", `${label}: ${value}`)); reportGrid.append(col);
        }
        const byStatus = make("p", "small text-secondary mt-3", `By status: ${Object.entries(reports.appointment_counts_by_status).map(([key, value]) => `${key} ${value}`).join(" · ") || "No appointments"}`);
        reportSection.content.append(reportGrid, byStatus); adminPanels["admin-reports"].append(reportSection.wrap);

        const knowledge = section("Assistant knowledge base", "Add reviewed hospital FAQs and policies. The assistant retrieves this material and shows its source with answers.");
        const knowledgeForm = make("form", "row g-2 mb-4");
        const kbTitle = make("input", "form-control"); kbTitle.placeholder = "Document title"; kbTitle.required = true; kbTitle.minLength = 2;
        const kbCategory = make("input", "form-control"); kbCategory.placeholder = "Category (e.g. appointments)"; kbCategory.value = "general"; kbCategory.required = true;
        const kbSource = make("input", "form-control"); kbSource.placeholder = "Source or department (optional)";
        const kbContent = make("textarea", "form-control"); kbContent.placeholder = "Paste verified public hospital information (20–50,000 characters). Do not include patient records."; kbContent.minLength = 20; kbContent.maxLength = 50000; kbContent.rows = 5; kbContent.required = true;
        const kbSubmit = make("button", "btn btn-primary", "Add to assistant knowledge"); kbSubmit.type = "submit";
        const kbMessage = make("span", "small text-secondary");
        for (const field of [kbTitle, kbCategory, kbSource, kbContent, kbSubmit, kbMessage]) { const col = make("div", field === kbContent ? "col-12" : "col-md-4"); col.append(field); knowledgeForm.append(col); }
        const kbList = make("div", "vstack gap-2");
        try {
            const chunks = await api("/assistant/knowledge?limit=100");
            if (!chunks.length) kbList.append(make("p", "text-secondary", "No knowledge documents have been added."));
            for (const chunk of chunks) {
                const row = make("div", "border rounded p-3 d-flex flex-wrap justify-content-between align-items-start gap-2");
                const info = make("div"); info.append(make("strong", "d-block", `${chunk.title} · ${chunk.category}`));
                info.append(make("small", "text-secondary", `${chunk.source || "No source set"} · ${chunk.is_active ? "Active" : "Inactive"} · ${chunk.content.slice(0, 180)}${chunk.content.length > 180 ? "…" : ""}`));
                const toggle = make("button", "btn btn-sm btn-outline-secondary", chunk.is_active ? "Deactivate" : "Activate"); toggle.type = "button";
                toggle.addEventListener("click", async () => { try { await api(`/assistant/knowledge/${chunk.id}/status`, { method: "PATCH", body: { is_active: !chunk.is_active } }); window.location.reload(); } catch (e) { alert(e.message); } });
                row.append(info, toggle); kbList.append(row);
            }
        } catch (error) { kbList.append(make("p", "text-danger small", error.message)); }
        knowledgeForm.addEventListener("submit", async (event) => {
            event.preventDefault(); kbSubmit.disabled = true;
            try { await api("/assistant/knowledge", { method: "POST", body: { title: kbTitle.value, category: kbCategory.value, source: kbSource.value || null, content: kbContent.value } }); window.location.reload(); }
            catch (error) { kbMessage.textContent = error.message; kbSubmit.disabled = false; }
        });
        knowledge.content.append(knowledgeForm, kbList); adminPanels["admin-knowledge"].append(knowledge.wrap);

        const depts = await api("/departments/");
        const deptSection = section("Department management", "Create departments and activate or deactivate existing services.");
        const deptForm = make("form", "row g-2 mb-3");
        const deptName = make("input", "form-control"); deptName.placeholder = "Department name"; deptName.required = true; deptName.minLength = 2;
        const deptDescription = make("input", "form-control"); deptDescription.placeholder = "Description";
        const deptCreate = make("button", "btn btn-primary", "Add department"); deptCreate.type = "submit";
        for (const field of [deptName, deptDescription, deptCreate]) { const col = make("div", "col-md-4"); col.append(field); deptForm.append(col); }
        const deptRows = make("div", "vstack gap-2");
        for (const dept of depts) {
            const row = make("div", "border rounded p-2 d-flex justify-content-between align-items-center gap-2");
            row.append(make("span", "", `${dept.name} · ${dept.is_active ? "Active" : "Inactive"}`));
            const edit = make("button", "btn btn-sm btn-outline-primary", "Edit"); edit.type = "button";
            edit.addEventListener("click", async () => { const name = prompt("Department name", dept.name); if (name === null) return; const description = prompt("Department description", dept.description || ""); if (description === null) return; try { await api(`/departments/${dept.id}`, { method: "PUT", body: { name, description } }); window.location.reload(); } catch (e) { alert(e.message); } });
            const toggle = make("button", "btn btn-sm btn-outline-secondary", dept.is_active ? "Deactivate" : "Activate"); toggle.type = "button";
            toggle.addEventListener("click", async () => { try { await api(`/departments/${dept.id}/status`, { method: "PATCH", body: { is_active: !dept.is_active } }); window.location.reload(); } catch (e) { alert(e.message); } });
            row.append(edit, toggle); deptRows.append(row);
        }
        deptForm.addEventListener("submit", async (event) => { event.preventDefault(); try { await api("/departments/", { method: "POST", body: { name: deptName.value, description: deptDescription.value || null } }); window.location.reload(); } catch (e) { alert(e.message); } });
        deptSection.content.append(deptForm, deptRows); adminPanels["admin-departments"].append(deptSection.wrap);

        const [staffUsers, allDoctors] = await Promise.all([api("/users/staff?limit=200"), api("/doctors/?active_only=false")]);
        const doctorUsers = staffUsers.filter((account) => account.role === "doctor" && account.is_active && !allDoctors.some((doctor) => doctor.user_id === account.id));
        const doctorSection = section("Doctor profiles", "Link an active doctor staff account to a department. Add schedules below.");
        const doctorForm = make("form", "row g-2 mb-3");
        const doctorUser = make("select", "form-select"); doctorUser.append(new Option("Choose doctor account", ""));
        doctorUsers.forEach((account) => doctorUser.append(new Option(`${account.full_name} · ${account.email}`, account.id)));
        const departmentSelect = make("select", "form-select"); departmentSelect.append(new Option("Choose department", ""));
        depts.filter((d) => d.is_active).forEach((d) => departmentSelect.append(new Option(d.name, d.id)));
        const qualification = make("input", "form-control"); qualification.placeholder = "Qualification"; qualification.required = true;
        const specialty = make("input", "form-control"); specialty.placeholder = "Specialization";
        const experience = make("input", "form-control"); experience.type = "number"; experience.min = "0"; experience.value = "0"; experience.placeholder = "Experience years";
        const fee = make("input", "form-control"); fee.type = "number"; fee.min = "0"; fee.step = "0.01"; fee.value = "0"; fee.placeholder = "Consultation fee";
        const doctorCreate = make("button", "btn btn-primary", "Create doctor profile"); doctorCreate.type = "submit";
        for (const field of [doctorUser, departmentSelect, qualification, specialty, experience, fee, doctorCreate]) { const col = make("div", "col-md-3"); col.append(field); doctorForm.append(col); }
        const doctorRows = make("div", "vstack gap-2");
        for (const d of allDoctors) {
            const row = make("div", "border rounded p-2"); row.append(make("span", "fw-semibold", `${d.user.full_name} · ${d.specialization || "General"} · ${d.department.name}`));
            const editDoctor = make("button", "btn btn-sm btn-outline-primary ms-2", "Edit profile"); editDoctor.type = "button";
            editDoctor.addEventListener("click", async () => {
                const specializationValue = prompt("Specialization", d.specialization || ""); if (specializationValue === null) return;
                const qualificationValue = prompt("Qualification", d.qualification); if (qualificationValue === null) return;
                const experienceValue = prompt("Years of experience", String(d.experience_years)); if (experienceValue === null) return;
                const feeValue = prompt("Consultation fee", String(d.consultation_fee)); if (feeValue === null) return;
                try { await api(`/doctors/${d.id}`, { method: "PUT", body: { specialization: specializationValue || null, qualification: qualificationValue, experience_years: Number(experienceValue), consultation_fee: Number(feeValue) } }); window.location.reload(); } catch (e) { alert(e.message); }
            }); row.append(editDoctor);
            const doctorStatus = make("button", "btn btn-sm btn-outline-secondary ms-2", d.is_active ? "Deactivate doctor" : "Reactivate doctor"); doctorStatus.type = "button";
            doctorStatus.addEventListener("click", async () => { try { await api(`/doctors/${d.id}/status`, { method: "PATCH", body: { is_active: !d.is_active } }); window.location.reload(); } catch (e) { alert(e.message); } }); row.append(doctorStatus);
            const scheduleLoad = make("button", "btn btn-sm btn-outline-primary ms-2", "Manage schedules"); scheduleLoad.type = "button";
            const scheduleBox = make("div", "mt-2"); scheduleLoad.addEventListener("click", async () => {
                scheduleBox.replaceChildren();
                try {
                    const schedules = await api(`/doctors/${d.id}/schedules/all`);
                    if (!schedules.length) scheduleBox.append(make("p", "small text-secondary", "No weekly schedules."));
                    for (const s of schedules) {
                        const line = make("div", "small d-flex gap-2 align-items-center mb-1", `${["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][s.day_of_week]} ${String(s.start_time).slice(0,5)}–${String(s.end_time).slice(0,5)} · ${s.slot_duration_minutes} min · ${s.is_active ? "Active" : "Inactive"}`);
                        const toggle = make("button", "btn btn-sm btn-link p-0", s.is_active ? "Deactivate" : "Activate"); toggle.type = "button";
                        toggle.addEventListener("click", async () => { try { await api(`/doctor-schedules/${s.id}/status`, { method: "PATCH", body: { is_active: !s.is_active } }); scheduleLoad.click(); } catch (e) { alert(e.message); } });
                        line.append(toggle); scheduleBox.append(line);
                    }
                    const form = make("form", "row g-2 mt-2");
                    const day = make("select", "form-select"); ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].forEach((label, i) => day.append(new Option(label, i)));
                    const start = make("input", "form-control"); start.type = "time"; start.required = true;
                    const end = make("input", "form-control"); end.type = "time"; end.required = true;
                    const duration = make("input", "form-control"); duration.type = "number"; duration.min = "1"; duration.value = "30"; duration.required = true;
                    const addSchedule = make("button", "btn btn-sm btn-primary", "Add schedule"); addSchedule.type = "submit";
                    for (const field of [day, start, end, duration, addSchedule]) { const col = make("div", "col-md-2"); col.append(field); form.append(col); }
                    form.addEventListener("submit", async (event) => { event.preventDefault(); try { await api(`/doctors/${d.id}/schedules`, { method: "POST", body: { day_of_week: Number(day.value), start_time: start.value, end_time: end.value, slot_duration_minutes: Number(duration.value) } }); scheduleLoad.click(); } catch (e) { alert(e.message); } });
                    scheduleBox.append(form);
                } catch (e) { scheduleBox.append(make("p", "text-danger small", e.message)); }
            });
            row.append(scheduleLoad, scheduleBox); doctorRows.append(row);
        }
        doctorForm.addEventListener("submit", async (event) => { event.preventDefault(); try { await api("/doctors/", { method: "POST", body: { user_id: Number(doctorUser.value), department_id: Number(departmentSelect.value), qualification: qualification.value, specialization: specialty.value || null, experience_years: Number(experience.value), consultation_fee: Number(fee.value) } }); window.location.reload(); } catch (e) { alert(e.message); } });
        doctorSection.content.append(doctorForm, doctorRows); adminPanels["admin-doctors"].append(doctorSection.wrap);

        const staffSection = section("Staff directory", "Review staff access and deactivate accounts when required.");
        const staffRows = make("div", "vstack gap-2");
        for (const account of staffUsers) {
            const row = make("div", "border rounded p-2 d-flex justify-content-between align-items-center gap-2");
            row.append(make("span", "", `${account.full_name} · ${account.email} · ${account.role} · ${account.is_active ? "Active" : "Inactive"}`));
            if (account.id !== user.id) {
                const toggle = make("button", "btn btn-sm btn-outline-secondary", account.is_active ? "Deactivate" : "Reactivate"); toggle.type = "button";
                toggle.addEventListener("click", async () => { try { await api(`/users/${account.id}/status`, { method: "PATCH", body: { is_active: !account.is_active } }); window.location.reload(); } catch (e) { alert(e.message); } }); row.append(toggle);
            }
            staffRows.append(row);
        }
        staffSection.content.append(staffRows); adminPanels["admin-staff"].append(staffSection.wrap);
        return adminPanels;
    }

    async function loadOperationsDashboard(root, user) {
        const isAdmin = ["admin", "administrator"].includes(user.role);
        const panelItems = [
            { id: "overview", label: "Overview", title: "Hospital overview", description: "Operational snapshot and appointment management.", mark: "◫" },
            { id: "frontdesk", label: "Front desk", title: "Patient services", description: "Find patients, book visits, check in, and manage today's queues.", mark: "＋" },
        ];
        if (isAdmin) panelItems.push({ id: "admin", label: "Administration", title: "Hospital administration", description: "Manage hospital services, staffing, schedules, and the assistant knowledge base.", mark: "⚙" });
        const panels = dashboardSections(root, panelItems);
        const deskPanels = dashboardSections(panels.frontdesk, [
            { id: "desk-checkin", label: "Check-in", title: "Appointment check-in", description: "Issue a digital queue token when a patient arrives.", mark: "✓" },
            { id: "desk-booking", label: "Patient & booking", title: "Patient search & booking", description: "Find a patient and book an available appointment slot.", mark: "＋" },
            { id: "desk-queue", label: "Queue control", title: "Queue operations", description: "Monitor today's doctor queues and update token status.", mark: "↗" },
        ]);
        const stats = await api("/dashboard/operations");
        const overview = section("Hospital overview", "Current totals from the hospital database.");
        const grid = make("div", "row g-3 mt-1");
        for (const [label, value] of [["Patients", stats.total_patients], ["Active doctors", stats.active_doctors], ["Departments", stats.active_departments], ["Appointments today", stats.appointments_today], ["Waiting tokens", stats.waiting_queue_today]]) {
            const col = make("div", "col-6 col-lg"); const card = make("div", "bg-light rounded-3 p-3 h-100");
            card.append(make("div", "h3 mb-1", value), make("div", "small text-secondary", label)); col.append(card); grid.append(col);
        }
        overview.content.append(grid); panels.overview.append(overview.wrap);

        const appointments = await api("/appointments?limit=50");
        const list = section("Appointments", "Operational appointment list.");
        appointmentList(list.content, appointments, true, () => window.location.reload(), "Cancelled by hospital staff"); panels.overview.append(list.wrap);

        const checkIn = section("Today's appointment check-in", "Issue or retrieve a digital queue token for a patient who has arrived.");
        const todayAppointments = appointments.filter((a) => a.appointment_date === localDate() && ["pending", "confirmed", "checked_in"].includes(a.status));
        if (!todayAppointments.length) checkIn.content.append(make("p", "text-secondary", "No eligible appointments in the current page for today."));
        for (const appointment of todayAppointments) {
            const row = make("div", "border rounded p-2 d-flex justify-content-between align-items-center gap-2");
            row.append(make("span", "", `Appointment #${appointment.id} · Doctor #${appointment.doctor_id} · ${appointment.status}`));
            const issue = make("button", "btn btn-sm btn-outline-primary", "Check in / issue token"); issue.type = "button";
            issue.addEventListener("click", async () => { issue.disabled = true; try { const token = await api(`/queue/appointments/${appointment.id}/token`, { method: "POST" }); issue.textContent = `Token ${token.token_number} · ${token.status}`; } catch (e) { alert(e.message); issue.disabled = false; } });
            row.append(issue); checkIn.content.append(row);
        }
        deskPanels["desk-checkin"].append(checkIn.wrap);

        const patientSearch = section("Find a patient", "Search by name, email, or phone.");
        const searchForm = make("form", "d-flex gap-2 mb-3"); const searchInput = make("input", "form-control");
        searchInput.placeholder = "Search patients"; const searchButton = make("button", "btn btn-outline-primary", "Search");
        searchButton.type = "submit"; const results = make("div", "vstack gap-2"); searchForm.append(searchInput, searchButton);
        patientSearch.content.append(searchForm, results); deskPanels["desk-booking"].append(patientSearch.wrap);
        let foundPatients = [];
        searchForm.addEventListener("submit", async (event) => {
            event.preventDefault(); results.replaceChildren();
            try {
                const patients = await api(`/patients?search_term=${encodeURIComponent(searchInput.value)}&limit=20`);
                foundPatients = patients;
                for (const patient of patients) {
                    const row = make("div", "border rounded p-2 d-flex justify-content-between align-items-center gap-2");
                    row.append(make("span", "", `${patient.user.full_name} · ${patient.user.email} · Patient #${patient.id}`));
                    const choose = make("button", "btn btn-sm btn-outline-primary", "Select patient"); choose.type = "button";
                    choose.addEventListener("click", () => { selectedPatient.value = patient.id; selectedName.textContent = `Booking for ${patient.user.full_name}`; });
                    row.append(choose); results.append(row);
                }
                if (!patients.length) results.append(make("p", "text-secondary", "No matching patients."));
            } catch (error) { results.append(make("p", "text-danger", error.message)); }
        });

        const desk = section("Reception desk: book and check in", "Select a patient from search, book an available slot, then issue a token for today's appointment.");
        const selectedPatient = make("input"); selectedPatient.type = "hidden";
        const selectedName = make("p", "text-secondary", "No patient selected.");
        const deskForm = make("form", "row g-2 align-items-end");
        const doctors = await api("/doctors/");
        const doctorSelect = make("select", "form-select"); doctorSelect.append(new Option("Choose doctor", ""));
        doctors.forEach((d) => doctorSelect.append(new Option(`${d.user.full_name} · ${d.specialization || "General"}`, d.id)));
        const dateInput = make("input", "form-control"); dateInput.type = "date"; dateInput.min = localDate(); dateInput.value = localDate();
        const reason = make("input", "form-control"); reason.placeholder = "Visit reason (optional)";
        const find = make("button", "btn btn-outline-primary", "Find times"); find.type = "button";
        const slotWrap = make("div", "d-flex flex-wrap gap-2 mt-3"); const deskMessage = make("p", "small text-secondary mt-2");
        for (const [label, field] of [["Doctor", doctorSelect], ["Date", dateInput], ["Visit reason", reason], ["", find]]) { const col = make("div", "col-md-3"); if (label) col.append(make("label", "form-label", label)); col.append(field); deskForm.append(col); }
        desk.content.append(selectedPatient, selectedName, deskForm, slotWrap, deskMessage); deskPanels["desk-booking"].append(desk.wrap);
        find.addEventListener("click", async () => {
            slotWrap.replaceChildren();
            if (!selectedPatient.value || !doctorSelect.value || !dateInput.value) { deskMessage.textContent = "Select a patient, doctor, and date first."; return; }
            try {
                const available = await api(`/doctors/${doctorSelect.value}/availability?appointment_date=${encodeURIComponent(dateInput.value)}`);
                for (const slot of available.slots) {
                    const b = make("button", "btn btn-sm btn-light border", String(slot.start_time).slice(0, 5)); b.type = "button";
                    b.addEventListener("click", async () => {
                        b.disabled = true;
                        try {
                            const appointment = await api("/appointments", { method: "POST", body: { patient_id: Number(selectedPatient.value), doctor_id: Number(doctorSelect.value), appointment_date: dateInput.value, start_time: slot.start_time, reason: reason.value || null } });
                            deskMessage.textContent = `Appointment #${appointment.id} booked.`; slotWrap.replaceChildren();
                            if (dateInput.value === localDate()) {
                                const token = await api(`/queue/appointments/${appointment.id}/token`, { method: "POST" });
                                deskMessage.textContent += ` Queue token ${token.token_number} issued.`;
                            }
                        } catch (error) { deskMessage.textContent = error.message; b.disabled = false; }
                    }); slotWrap.append(b);
                }
                if (!available.slots.length) deskMessage.textContent = "No open slots for the selected date.";
            } catch (error) { deskMessage.textContent = error.message; }
        });

        const queueSection = section("Today's queues", "Reception staff can issue tokens for booked appointments and monitor each doctor's queue.");
        const queueDoctor = make("select", "form-select mb-3"); queueDoctor.append(new Option("Choose doctor", ""));
        doctors.forEach((d) => queueDoctor.append(new Option(`${d.user.full_name} · ${d.specialization || "General"}`, d.id)));
        const queueRows = make("div", "vstack gap-2");
        const queueReload = make("button", "btn btn-sm btn-outline-primary mb-3", "Load today's queue"); queueReload.type = "button";
        const callNext = make("button", "btn btn-sm btn-primary mb-3 ms-2", "Call next patient"); callNext.type = "button";
        queueSection.content.append(queueDoctor, queueReload, callNext, queueRows); deskPanels["desk-queue"].append(queueSection.wrap);
        callNext.addEventListener("click", async () => { if (!queueDoctor.value) return; try { const token = await api(`/queue/doctors/${queueDoctor.value}/call-next`, { method: "POST" }); queueRows.prepend(make("div", "alert alert-success", `Called token ${token.token_number}.`)); queueReload.click(); } catch (error) { alert(error.message); } });
        queueReload.addEventListener("click", async () => {
            queueRows.replaceChildren(); if (!queueDoctor.value) return;
            try {
                const tokens = await api(`/queue/doctors/${queueDoctor.value}/today`);
                if (!tokens.length) queueRows.append(make("p", "text-secondary", "No tokens today."));
                for (const token of tokens) {
                    const row = make("div", "border rounded p-2 d-flex flex-wrap justify-content-between align-items-center gap-2");
                    row.append(make("span", "", `Token ${token.token_number} · Appointment #${token.appointment_id} · ${token.status}`));
                    const next = { waiting: "called", called: "in_consultation", in_consultation: "completed", skipped: "called" }[token.status];
                    if (next) {
                        const action = make("button", "btn btn-sm btn-outline-primary", `Mark ${next.replaceAll("_", " ")}`); action.type = "button";
                        action.addEventListener("click", async () => { try { await api(`/queue/tokens/${token.id}/status`, { method: "PATCH", body: { status: next } }); queueReload.click(); } catch (error) { alert(error.message); } }); row.append(action);
                    }
                    queueRows.append(row);
                }
            } catch (error) { queueRows.append(make("p", "text-danger", error.message)); }
        });

        if (isAdmin) {
            const adminPanels = await loadAdminManagement(panels.admin);
            const staff = section("Create staff account", "Staff accounts are created by administrators.");
            const form = make("form", "row g-2");
            const name = make("input", "form-control"); name.placeholder = "Full name"; name.required = true; name.minLength = 3;
            const email = make("input", "form-control"); email.placeholder = "Email"; email.type = "email"; email.required = true;
            const password = make("input", "form-control"); password.placeholder = "Temporary password (12+ characters)"; password.type = "password"; password.minLength = 12; password.required = true;
            const role = make("select", "form-select"); for (const value of ["doctor", "receptionist", "admin"]) role.append(new Option(value, value));
            const submit = make("button", "btn btn-outline-primary", "Create account"); submit.type = "submit";
            const message = make("span", "small text-secondary");
            for (const field of [name, email, password, role, submit, message]) { const col = make("div", "col-md-4"); col.append(field); form.append(col); }
            staff.content.append(form); adminPanels["admin-staff"].append(staff.wrap);
            form.addEventListener("submit", async (event) => {
                event.preventDefault();
                try {
                    await api("/users/staff", { method: "POST", body: { full_name: name.value, email: email.value, password: password.value, role: role.value } });
                    message.textContent = "Staff account created."; form.reset();
                } catch (error) { message.textContent = error.message; }
            });
        }
    }

    async function loadDashboard() {
        const root = $("#dashboard-root"); if (!root) return;
        if (!sessionStorage.getItem("careease-token")) { window.location.assign("/login"); return; }
        $("#logout-button").addEventListener("click", () => {
            sessionStorage.removeItem("careease-token"); sessionStorage.removeItem("careease-user"); window.location.assign("/");
        });
        try {
            const user = await api("/auth/me"); $("#dashboard-title").textContent = `Hello, ${user.full_name}`;
            $("#dashboard-subtitle").textContent = `Signed in as ${user.role}.`;
            if (user.role === "patient") await loadPatientDashboard(root);
            else if (user.role === "doctor") await loadDoctorDashboard(root, user);
            else if (["admin", "administrator", "receptionist"].includes(user.role)) await loadOperationsDashboard(root, user);
            else throw new Error("This account has no dashboard role.");
        } catch (error) { tell($("#dashboard-message"), error.message, "danger"); }
    }

    function initAuth() {
        const message = $("#auth-message");
        const login = $("#login-form");
        if (login) login.addEventListener("submit", async (event) => {
            event.preventDefault();
            try {
                const result = await api("/auth/login", { method: "POST", body: { email: $("#login-email").value, password: $("#login-password").value } });
                sessionStorage.setItem("careease-token", result.access_token); sessionStorage.setItem("careease-user", JSON.stringify(result.user));
                window.location.assign("/dashboard");
            } catch (error) { tell(message, error.message, "danger"); }
        });
        const register = $("#register-form");
        if (register) register.addEventListener("submit", async (event) => {
            event.preventDefault();
            try {
                const result = await api("/auth/register", { method: "POST", body: {
                    full_name: $("#register-name").value, email: $("#register-email").value,
                    phone: $("#register-phone").value, password: $("#register-password").value,
                } });
                $("#login-email").value = result.email; tell(message, "Account created. Sign in to continue.", "success"); register.reset();
            } catch (error) { tell(message, error.message, "danger"); }
        });
    }

    async function initDirectory() {
        const departmentsRoot = $("#department-list"); const doctorsRoot = $("#doctor-list");
        if (!departmentsRoot || !doctorsRoot) return;
        const message = $("#directory-message");
        try {
            const [departments, doctors] = await Promise.all([api("/departments/?active_only=true"), api("/doctors/")]);
            if (!departments.length) departmentsRoot.append(make("p", "text-secondary", "No department listings yet."));
            for (const item of departments) {
                const card = make("div", "directory-department");
                card.append(make("span", "directory-department-mark", "＋"), make("div", "fw-semibold", item.name));
                if (item.description) card.append(make("p", "small text-secondary mb-0", item.description)); departmentsRoot.append(card);
            }
            const search = $("#doctor-search");
            const drawDoctors = () => {
                doctorsRoot.replaceChildren(); const term = search.value.trim().toLowerCase();
                const matches = doctors.filter((item) => `${item.user?.full_name || ""} ${item.specialization || ""} ${item.department?.name || ""}`.toLowerCase().includes(term));
                for (const doctor of matches) {
                    const card = make("article", "directory-doctor");
                    const name = doctor.user?.full_name || `Doctor ${doctor.id}`;
                    const profile = make("div", "directory-doctor-profile");
                    profile.append(make("span", "directory-doctor-avatar", name.split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase()));
                    const identity = make("div"); identity.append(make("h3", "", name), make("p", "", `${doctor.specialization || "General"} · ${doctor.department?.name || "Department"}`));
                    profile.append(identity); card.append(profile);
                    card.append(make("p", "directory-doctor-qualification", `${doctor.qualification} · ${doctor.experience_years} years experience`));
                    const action = make("a", "directory-doctor-action", "Book an appointment →"); action.href = "/login"; card.append(action);
                    doctorsRoot.append(card);
                }
                if (!matches.length) doctorsRoot.append(make("p", "text-secondary", "No matching doctors."));
            };
            search.addEventListener("input", drawDoctors); drawDoctors();
        } catch (error) { tell(message, error.message, "danger"); }
    }

    function initAssistant() {
        const form = $("#assistant-form"); if (!form) return;
        form.addEventListener("submit", async (event) => {
            event.preventDefault(); const answer = $("#assistant-answer");
            answer.replaceChildren(make("p", "text-secondary", "Checking verified hospital information…"));
            try {
                const result = await api("/assistant/chat", { method: "POST", body: { question: $("#assistant-question").value } });
                answer.replaceChildren(make("p", "mb-2", result.answer));
                for (const source of result.sources || []) answer.append(make("small", "text-secondary d-block", `Source: ${source.title}${source.source ? ` · ${source.source}` : ""}`));
            } catch (error) { answer.replaceChildren(make("p", "text-danger", error.message)); }
        });
    }

    function initSymptomCheck() {
        const form = $("#symptom-check-form"); if (!form) return;
        const submit = form.querySelector("button[type=submit]");
        const output = $("#symptom-result");
        form.addEventListener("submit", async (event) => {
            event.preventDefault(); output.hidden = false; output.replaceChildren(make("p", "text-secondary mb-0", "Reviewing the information you entered…")); submit.disabled = true;
            const rawTemperature = $("#symptom-temperature").value;
            try {
                const result = await api("/assistant/symptom-check", { method: "POST", body: {
                    age_group: $("#symptom-age").value,
                    duration: $("#symptom-duration").value,
                    symptoms: $("#symptom-description").value,
                    temperature_c: rawTemperature ? Number(rawTemperature) : null,
                } });
                output.replaceChildren();
                const labels = { emergency_now: "Emergency care now", urgent_medical_review: "Urgent medical review", contact_clinician: "Contact a clinician" };
                const resultHeading = make("div", `symptom-level ${result.urgency}`);
                resultHeading.append(make("span", "symptom-level-dot"), make("strong", "", labels[result.urgency] || "Medical guidance"));
                output.append(resultHeading, make("p", "symptom-message mt-3", result.message));
                const steps = make("ul", "symptom-steps");
                for (const step of result.next_steps) steps.append(make("li", "", step));
                output.append(steps);
                for (const source of result.sources || []) {
                    if (!source.source) continue;
                    let parsed;
                    try { parsed = new URL(source.source); } catch (_) { continue; }
                    if (parsed.protocol !== "https:") continue;
                    const link = make("a", "small source-link", `Guidance source: ${source.title}`); link.href = parsed.href; link.target = "_blank"; link.rel = "noopener noreferrer"; output.append(link);
                }
            } catch (error) { output.replaceChildren(make("p", "text-danger mb-0", error.message)); }
            finally { submit.disabled = false; }
        });
    }

    function initPasswordChange() {
        const form = $("#password-form"); if (!form) return;
        form.addEventListener("submit", async (event) => {
            event.preventDefault(); const message = $("#password-message");
            if ($("#new-password").value !== $("#confirm-password").value) { message.textContent = "New password confirmation does not match."; return; }
            try {
                await api("/auth/change-password", { method: "POST", body: { current_password: $("#current-password").value, new_password: $("#new-password").value, confirm_new_password: $("#confirm-password").value } });
                message.textContent = "Password updated. Sign in again with your new password.";
                sessionStorage.removeItem("careease-token");
                setTimeout(() => window.location.assign("/login"), 900);
            } catch (error) { message.textContent = error.message; }
        });
    }

    function initAccountNavigation() {
        const link = $("#nav-account-link");
        if (link && sessionStorage.getItem("careease-token")) {
            link.href = "/dashboard";
            link.replaceChildren(document.createTextNode("My dashboard "));
            const arrow = make("span", "", "→"); arrow.setAttribute("aria-hidden", "true"); link.append(arrow);
        }
    }

    document.addEventListener("DOMContentLoaded", () => {
        initAuth(); initDirectory(); initAssistant(); initSymptomCheck(); initPasswordChange(); initAccountNavigation(); loadDashboard();
    });
})();

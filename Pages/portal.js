// Lab portal: the inbox of requests sent to the signed-in lab, with quotes
// and status changes. Uses SAMPLE_REQUESTS, CATEGORIES and the helper
// functions from data.js.
//
// Until the Flask back end exists, changes are saved in this browser's
// localStorage so they survive a page reload. "Reset demo data" puts the
// sample requests back.

// ---------- Only signed-in labs can see this page ----------
// This runs straight away, before the page is drawn, so nobody sees the
// portal flash up before being sent away. (On the real site, Flask must
// also check this on the server: anything in the browser can be changed.)
const savedLab = localStorage.getItem("openlabLab");
if (savedLab === null) {
    // replace() swaps this page out of the history, so Back doesn't return here
    window.location.replace("lab-login.html");
}

document.addEventListener("DOMContentLoaded", () => {
    if (savedLab === null) return;
    const session = JSON.parse(savedLab);

    const FEE_PERCENT = 12;
    const STORAGE_KEY = "openlabRequests";

    const STATUS_LABELS = {
        requested: "Requested",
        quoted: "Quoted",
        accepted: "Accepted",
        in_progress: "In progress",
        delivered: "Results delivered",
        declined: "Declined",
    };

    // Each tab collects the requests in certain statuses
    const GROUPS = [
        { key: "new", label: "TO QUOTE", statuses: ["requested"] },
        { key: "waiting", label: "WAITING", statuses: ["quoted"] },
        { key: "active", label: "TO RUN", statuses: ["accepted", "in_progress"] },
        { key: "closed", label: "CLOSED", statuses: ["delivered", "declined"] },
    ];

    const tabs = document.getElementById("tabs");
    const list = document.getElementById("inbox-list");
    const detail = document.getElementById("detail");

    // ---------- Saved data ----------
    function loadRequests() {
        const saved = localStorage.getItem(STORAGE_KEY);
        // JSON.parse(JSON.stringify(...)) makes a full copy, so changes don't
        // touch the original sample data
        return saved ? JSON.parse(saved) : JSON.parse(JSON.stringify(SAMPLE_REQUESTS));
    }

    function saveRequests() {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(allRequests));
    }

    const allRequests = loadRequests();

    // Only this lab's requests, never another lab's
    function myRequests() {
        return allRequests.filter((request) => request.labId === session.labId);
    }

    function groupFor(status) {
        return GROUPS.find((group) => group.statuses.includes(status));
    }

    // ---------- Header ----------
    const lab = LABS.find((item) => item.id === session.labId);
    document.getElementById("lab-name").textContent = lab ? lab.name.toUpperCase() : "LAB PORTAL";
    document.getElementById("signed-in-as").textContent = `Signed in as ${session.name}`;

    // ---------- Which tab and request are showing ----------
    let currentGroup = (GROUPS.find((group) => myRequests().some((r) => group.statuses.includes(r.status))) || GROUPS[0]).key;
    let selectedId = null;

    // ---------- Tabs ----------
    function renderTabs() {
        tabs.replaceChildren(); // removes everything inside
        GROUPS.forEach((group) => {
            const howMany = myRequests().filter((r) => group.statuses.includes(r.status)).length;
            const tab = el("button", "tab", group.label);
            tab.type = "button";
            tab.setAttribute("role", "tab");
            tab.setAttribute("aria-selected", String(group.key === currentGroup));
            tab.append(el("span", "tab-count", String(howMany)));
            tab.addEventListener("click", () => {
                currentGroup = group.key;
                render();
            });
            tabs.append(tab);
        });
    }

    // ---------- Inbox list ----------
    function renderList() {
        list.replaceChildren();
        const group = GROUPS.find((g) => g.key === currentGroup);
        const items = myRequests().filter((r) => group.statuses.includes(r.status));

        if (items.length === 0) {
            list.append(el("li", "empty", "Nothing here right now."));
            return;
        }
        items.forEach((request) => {
            const item = el("li");
            const button = el("button", "inbox-item" + (request.id === selectedId ? " selected" : ""));
            button.type = "button";
            button.append(el("span", "inbox-method", request.method));
            button.append(el("span", "inbox-meta", `${request.customer} · needed by ${formatDate(request.deadline)}`));
            button.append(el("span", `status status-${request.status}`, STATUS_LABELS[request.status]));
            button.addEventListener("click", () => {
                selectedId = request.id;
                render();
            });
            item.append(button);
            list.append(item);
        });
    }

    // ---------- Small building blocks for the detail panel ----------
    function factsList(rows) {
        const dl = el("dl", "facts");
        rows.forEach(([label, value]) => {
            const row = el("div");
            row.append(el("dt", "", label), el("dd", "", value));
            dl.append(row);
        });
        return dl;
    }

    function panel(title, strong) {
        const box = el("section", strong ? "panel panel-strong" : "panel");
        box.append(el("h2", "panel-title", title));
        return box;
    }

    // A labelled field with an error slot underneath, like the sign-in form
    function field(id, labelText, input) {
        const wrap = el("div", "field");
        const label = el("label", "", labelText);
        label.htmlFor = id;
        input.id = id;
        const error = el("p", "field-error");
        error.id = `${id}-error`;
        error.hidden = true;
        input.setAttribute("aria-describedby", error.id);
        wrap.append(label, input, error);
        return wrap;
    }

    function setFieldError(input, message) {
        const slot = document.getElementById(`${input.id}-error`);
        slot.textContent = message;
        slot.hidden = !message;
        input.setAttribute("aria-invalid", message ? "true" : "false");
    }

    // Changes a request, saves, and redraws the page. The request moves to
    // the tab for its new status, so it stays on screen.
    function update(request, changes) {
        Object.assign(request, changes); // copies every field in "changes" onto the request
        saveRequests();
        currentGroup = groupFor(request.status).key;
        render();
    }

    // ---------- Actions for each status ----------
    function quoteForm(request) {
        const box = panel("SEND A QUOTE", true);
        const form = el("form", "form");
        form.noValidate = true;

        const price = el("input");
        price.inputMode = "decimal"; // shows a number keyboard on phones
        price.autocomplete = "off";
        const days = el("input");
        days.type = "number";
        days.min = "1";
        days.max = "120";
        const note = el("textarea");
        note.rows = 3;
        note.maxLength = 1000;

        // Live breakdown of the price, updated as the lab types
        const payout = el("dl", "payout");
        const feeValue = el("dd", "", "—");
        const payoutValue = el("dd", "", "—");
        [[`OpenLab fee (${FEE_PERCENT}%)`, feeValue], ["Your lab receives", payoutValue]].forEach(([label, value]) => {
            const row = el("div");
            row.append(el("dt", "", label), value);
            payout.append(row);
        });

        // Turns what was typed into cents, or null if it isn't a valid amount
        function priceInCents() {
            const dollars = parseFloat(price.value);
            if (isNaN(dollars) || dollars <= 0 || dollars > 100000) return null;
            return Math.round(dollars * 100);
        }

        function updatePayout() {
            const cents = priceInCents();
            if (cents === null) {
                feeValue.textContent = "—";
                payoutValue.textContent = "—";
                return;
            }
            const fee = Math.round((cents * FEE_PERCENT) / 100);
            feeValue.textContent = formatMoney(fee);
            payoutValue.textContent = formatMoney(cents - fee);
        }
        price.addEventListener("input", updatePayout);

        const submit = el("button", "btn btn-block", "SEND QUOTE");
        submit.type = "submit";

        form.append(
            field("quote-price", "Price to the customer, CAD", price),
            payout,
            field("quote-days", "Turnaround in days", days),
            field("quote-note", "Note to the customer (optional)", note),
            submit,
        );

        form.addEventListener("submit", (event) => {
            event.preventDefault();
            const cents = priceInCents();
            const dayCount = Number(days.value);

            setFieldError(price, cents === null ? "Enter a price, like 450 or 450.00." : "");
            // Number.isInteger rules out blanks, decimals like 4.5, and text
            const daysOk = Number.isInteger(dayCount) && dayCount >= 1 && dayCount <= 120;
            setFieldError(days, daysOk ? "" : "Enter a whole number of days from 1 to 120.");
            if (cents === null || !daysOk) return;

            update(request, {
                status: "quoted",
                quote: { totalCents: cents, days: dayCount },
                note: note.value.trim(),
            });
        });

        box.append(form);
        return box;
    }

    function declineForm(request) {
        const box = panel("CAN'T RUN THIS TEST?");
        const form = el("form", "form");
        const reason = el("textarea");
        reason.rows = 2;
        reason.maxLength = 500;
        const submit = el("button", "btn btn-block", "DECLINE REQUEST");
        submit.type = "submit";
        form.append(field("decline-reason", "Reason for the customer (optional)", reason), submit);
        form.addEventListener("submit", (event) => {
            event.preventDefault();
            update(request, { status: "declined", declineReason: reason.value.trim() });
        });
        box.append(form);
        return box;
    }

    function startPanel(request) {
        const box = panel("QUOTE ACCEPTED", true);
        box.append(el("p", "", `The customer accepted your quote of ${formatMoney(request.quote.totalCents)}. Start the test once the sample arrives.`));
        const button = el("button", "btn btn-block", "MARK AS IN PROGRESS");
        button.type = "button";
        button.addEventListener("click", () => update(request, { status: "in_progress" }));
        box.append(button);
        return box;
    }

    function deliverForm(request) {
        const box = panel("POST RESULTS", true);
        const form = el("form", "form");
        form.noValidate = true;
        const summary = el("textarea");
        summary.rows = 6;
        summary.maxLength = 5000;
        const submit = el("button", "btn btn-block", "DELIVER RESULTS");
        submit.type = "submit";
        form.append(field("results-summary", "Summary of results", summary), submit);
        form.addEventListener("submit", (event) => {
            event.preventDefault();
            const text = summary.value.trim();
            setFieldError(summary, text.length < 20 ? "Write at least 20 characters so the customer has something to go on." : "");
            if (text.length < 20) return;
            update(request, { status: "delivered", results: text });
        });
        box.append(form);
        return box;
    }

    function closedPanel(request) {
        if (request.status === "delivered") {
            const box = panel("RESULTS DELIVERED");
            box.append(el("p", "report-text", request.results));
            box.append(factsList([["Paid to your lab", formatMoney(request.quote.totalCents - Math.round((request.quote.totalCents * FEE_PERCENT) / 100))]]));
            return box;
        }
        const box = panel("DECLINED");
        box.append(el("p", "", request.declineReason || "No reason was given."));
        return box;
    }

    // ---------- Detail panel ----------
    function renderDetail() {
        const request = myRequests().find((r) => r.id === selectedId);
        detail.replaceChildren();
        if (!request) {
            detail.append(el("p", "select-prompt", "Choose a request to see its details."));
            return;
        }

        const stack = el("div", "panel-stack");

        const info = el("section", "panel");
        const head = el("div", "panel-head");
        head.append(el("h2", "panel-title", request.method.toUpperCase()));
        head.append(el("span", `status status-${request.status}`, STATUS_LABELS[request.status]));
        info.append(head);
        info.append(factsList([
            ["Customer", request.organization ? `${request.customer}, ${request.organization}` : request.customer],
            ["Contact", request.email],
            ["Test type", CATEGORIES[request.category]],
            ["Material", request.material],
            ["Samples", String(request.quantity)],
            ["Needed by", formatDate(request.deadline)],
            ["Budget", request.budgetCents ? formatMoney(request.budgetCents) : "Not given"],
            ["Details", request.details],
        ]));
        stack.append(info);

        if (request.status === "requested") {
            stack.append(quoteForm(request), declineForm(request));
        } else if (request.status === "quoted") {
            const box = panel("WAITING FOR THE CUSTOMER");
            box.append(factsList([
                ["Your quote", formatMoney(request.quote.totalCents)],
                ["Turnaround", `${request.quote.days} days`],
                ["Note", request.note || "None"],
            ]));
            stack.append(box);
        } else if (request.status === "accepted") {
            stack.append(startPanel(request));
        } else if (request.status === "in_progress") {
            stack.append(deliverForm(request));
        } else {
            stack.append(closedPanel(request));
        }

        detail.append(stack);
    }

    function render() {
        renderTabs();
        renderList();
        renderDetail();
    }

    // ---------- Sign out and reset ----------
    document.getElementById("sign-out").addEventListener("click", () => {
        localStorage.removeItem("openlab-lab");
        window.location.href = "lab-login.html";
    });

    document.getElementById("reset-demo").addEventListener("click", () => {
        localStorage.removeItem(STORAGE_KEY);
        window.location.reload();
    });

    render();
});

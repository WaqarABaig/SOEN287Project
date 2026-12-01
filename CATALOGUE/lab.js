// Lab page: shows one lab, chosen by the address, e.g. lab.html?id=atwater
// Uses LABS, CATEGORIES and the helper functions from data.js.

document.addEventListener("DOMContentLoaded", () => {
    const content = document.getElementById("lab-content");
    const crumb = document.getElementById("crumb-name");

    const labId = new URLSearchParams(window.location.search).get("id");
    const lab = LABS.find((item) => item.id === labId);

    // ---------- Unknown or missing id ----------
    if (!lab) {
        crumb.textContent = "Not found";
        document.title = "Lab not found · OpenLab";
        const box = el("section", "not-found");
        box.append(el("h1", "page-title", "LAB NOT FOUND"));
        box.append(el("p", "lede", "This lab doesn't exist or is no longer taking requests."));
        const back = el("a", "btn", "SEE ALL LABS");
        back.href = "labs.html";
        box.append(back);
        content.append(box);
        return;
    }

    crumb.textContent = lab.name;
    document.title = `${lab.name} · OpenLab`;

    // ---------- Top: name, summary and the "Request a test" box ----------
    const hero = el("section", "lab-hero");

    const intro = el("div");
    const kind = lab.type === "university" ? "University core facility" : "Independent lab";
    intro.append(el("p", "lab-hero-type", `${kind} · ${lab.city}`));
    intro.append(el("h1", "page-title", lab.name.toUpperCase()));
    intro.append(el("p", "lede", lab.summary));

    const buyBox = el("aside", "buy-box");
    buyBox.setAttribute("aria-label", "Request a test");
    const facts = el("dl", "buy-facts");
    [["Tests from", formatMoneyShort(startingPrice(lab))], ["Fastest", `${fastestDays(lab)} days`]].forEach(([label, value]) => {
        const row = el("div");
        row.append(el("dt", "", label), el("dd", "", value));
        facts.append(row);
    });

    // Signed-in customers go straight to the request form; everyone else
    // signs in first and is then sent on to it.
    const requestPage = `request.html?lab=${lab.id}`;
    const signedIn = localStorage.getItem("openlabUser") !== null;
    const button = el("a", "btn btn-block", "REQUEST A TEST");
    // encodeURIComponent makes the "?" and "=" safe to put inside another address
    button.href = signedIn ? requestPage : `login.html?next=${encodeURIComponent(requestPage)}`;

    buyBox.append(facts, button, el("p", "muted", "You'll get a fixed quote before paying anything."));
    hero.append(intro, buyBox);

    // ---------- Tests table ----------
    const testsSection = el("section", "detail-section");
    testsSection.setAttribute("aria-labelledby", "tests-title");
    const testsTitle = el("h2", "detail-title", "TESTS OFFERED");
    testsTitle.id = "tests-title";

    const table = el("table", "table");
    const head = el("thead");
    const headRow = el("tr");
    ["Test", "Type", "From", "Typical turnaround"].forEach((label) => {
        const th = el("th", "", label);
        th.scope = "col"; // tells screen readers this heading belongs to the column below it
        headRow.append(th);
    });
    head.append(headRow);

    const body = el("tbody");
    lab.tests.forEach((test) => {
        const row = el("tr");
        const name = el("th", "", test.name);
        name.scope = "row";
        row.append(name, el("td", "", CATEGORIES[test.category]), el("td", "", formatMoneyShort(test.fromCents)), el("td", "", `${test.days} days`));
        body.append(row);
    });
    table.append(head, body);

    const wrap = el("div", "table-wrap");
    wrap.append(table);
    testsSection.append(testsTitle, wrap, el("p", "muted", "Final prices depend on your sample and are set in the lab's quote."));

    // ---------- Instruments and sample instructions ----------
    const more = el("section", "detail-section split");
    const instruments = el("div");
    instruments.append(el("h2", "detail-title", "INSTRUMENTS"));
    const list = el("ul", "plain-list");
    lab.instruments.forEach((name) => list.append(el("li", "", name)));
    instruments.append(list);

    const sending = el("div");
    sending.append(el("h2", "detail-title", "SENDING YOUR SAMPLE"));
    sending.append(el("p", "lede", lab.sampleInstructions));
    more.append(instruments, sending);

    content.append(hero, testsSection, more);
});

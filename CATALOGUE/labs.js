// Labs marketplace: builds the lab cards, then filters and sorts them live.
// Uses LABS, CATEGORIES and the helper functions from data.js, which the
// page loads first.

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("lab-filters");
    const searchBox = document.getElementById("filter-search");
    const sortSelect = document.getElementById("sort-labs");
    const grid = document.getElementById("lab-grid");
    const count = document.getElementById("results-count");
    const noResults = document.getElementById("no-results");

    // ---------- Build one card per lab ----------
    function buildCard(lab) {
        const card = el("article", "lab-card");

        // Saved on the card so filtering and sorting can read them later.
        // Everything in "dataset" is stored as text.
        card.dataset.search = [lab.name, lab.city, ...lab.instruments, ...lab.tests.map((t) => t.name)]
            .join(" ")
            .toLowerCase();
        card.dataset.categories = lab.categories.join(" ");
        card.dataset.type = lab.type;
        card.dataset.price = startingPrice(lab);
        card.dataset.days = fastestDays(lab);

        const link = el("a");
        link.href = `lab.html?id=${lab.id}`;

        const kind = lab.type === "university" ? "University core facility" : "Independent lab";
        link.append(el("p", "lab-type", `${kind} · ${lab.city}`));
        link.append(el("h3", "lab-name", lab.name.toUpperCase()));

        const tags = el("ul", "tags");
        lab.categories.forEach((key) => tags.append(el("li", "", CATEGORIES[key])));
        link.append(tags);

        const facts = el("dl", "lab-facts");
        [["Tests from", formatMoneyShort(startingPrice(lab))], ["Fastest", `${fastestDays(lab)} days`]].forEach(([label, value]) => {
            const row = el("div");
            row.append(el("dt", "", label), el("dd", "", value));
            facts.append(row);
        });
        link.append(facts);

        card.append(link);
        return card;
    }

    const cards = LABS.map(buildCard);
    cards.forEach((card) => grid.append(card));

    // ---------- Read filters from the address bar ----------
    // The home page links here as labs.html?category=thermal, and a search
    // can be shared as a link like labs.html?q=tensile
    const params = new URLSearchParams(window.location.search);
    const startCategory = params.get("category");
    const startSearch = params.get("q");

    if (startCategory) {
        const box = form.querySelector(`input[name="category"][value="${CSS.escape(startCategory)}"]`);
        if (box) box.checked = true;
    }
    if (startSearch) {
        searchBox.value = startSearch;
    }

    // Narrow screens start with the filter box closed, to show results first.
    if (window.matchMedia("(max-width: 860px)").matches) {
        form.closest("details").open = false;
    }

    // ---------- Filtering ----------
    function checkedValues(name) {
        return Array.from(form.querySelectorAll(`input[name="${name}"]:checked`)).map((box) => box.value);
    }

    function matches(card, filters) {
        if (filters.text && !card.dataset.search.includes(filters.text)) return false;

        // .some() is true if at least one of the checked categories is on the card
        const cardCategories = card.dataset.categories.split(" ");
        if (filters.categories.length && !filters.categories.some((c) => cardCategories.includes(c))) return false;

        if (filters.types.length && !filters.types.includes(card.dataset.type)) return false;
        if (filters.maxDays && Number(card.dataset.days) > filters.maxDays) return false;
        return true;
    }

    // ---------- Sorting ----------
    // .sort() uses this to compare two cards: a negative answer puts a first,
    // a positive answer puts b first.
    function compareCards(a, b) {
        if (sortSelect.value === "price") {
            return a.dataset.price < b.dataset.price ? -1 : 1;
        }
        if (sortSelect.value === "days") {
            return Number(a.dataset.days) - Number(b.dataset.days);
        }
        return cards.indexOf(a) - cards.indexOf(b); // original order
    }

    // ---------- Update the page ----------
    function update() {
        const filters = {
            text: searchBox.value.trim().toLowerCase(),
            categories: checkedValues("category"),
            types: checkedValues("type"),
            maxDays: Number(form.querySelector("#filter-days").value) || 0,
        };

        // .slice() makes a copy, so sorting doesn't reorder the original list
        const sorted = cards.slice().sort(compareCards);
        let shown = 0;
        sorted.forEach((card) => {
            card.hidden = !matches(card, filters);
            if (!card.hidden) shown += 1;
            // Appending a card that's already on the page moves it to the end,
            // so this puts them in sorted order
            grid.append(card);
        });

        count.textContent = shown === cards.length ? `${shown} labs` : `${shown} of ${cards.length} labs`;

        noResults.hidden = shown !== 0;
        if (shown === 0) {
            const query = searchBox.value.trim();
            noResults.innerHTML = query
                ? `No labs match <strong>"${query}"</strong> with these filters. Try removing a filter.`
                : "No labs match these filters. Try removing a filter.";
        }
    }

    form.addEventListener("input", update);
    form.addEventListener("change", update);
    sortSelect.addEventListener("change", update);
    // Pressing Enter in the search box would reload the page; filtering is live instead
    form.addEventListener("submit", (event) => event.preventDefault());
    // "reset" fires before the browser clears the fields, so wait a moment
    form.addEventListener("reset", () => setTimeout(update, 0));

    update();
});

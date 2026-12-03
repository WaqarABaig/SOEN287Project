/* Labs marketplace (/labs): filters and sorts the lab cards live, with no
   page reload. This is the site's main dynamic JavaScript feature.

   Flask has already written one card per lab into the page (labs.html).
   Each card carries what this script needs in data-* attributes:
   data-categories="mechanical thermal"   data-type="independent"
   data-price="9000"   data-days="4"   data-search="atwater ... tensile ..."
   So this script only shows, hides and reorders cards: it never builds HTML
   from text, which keeps it safe from cross-site scripting. */

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("lab-filters");
    const grid = document.getElementById("lab-grid");
    const searchBox = document.getElementById("filter-search");
    const daysSelect = document.getElementById("filter-days");
    const sortSelect = document.getElementById("sort-labs");
    const count = document.getElementById("results-count");
    const noResults = document.getElementById("no-results");
    const filterBox = document.querySelector(".filters");

    /* The cards in the order Flask wrote them: the "Recommended" order */
    const cards = Array.from(grid.querySelectorAll(".lab-card"));

    /* On phones, start with the filters closed so the results show first */
    if (window.matchMedia("(max-width: 860px)").matches) {
        filterBox.removeAttribute("open");
    }

    /* The values of the ticked boxes in one group, e.g. ["mechanical", "thermal"] */
    function checkedValues(name) {
        return Array.from(form.querySelectorAll(`input[name="${name}"]:checked`))
            .map((box) => box.value);
    }

    function matches(card, filters) {
        const cardCategories = card.dataset.categories.split(" ");
        /* No box ticked in a group means "any" */
        if (filters.categories.length && !filters.categories.some((c) => cardCategories.includes(c))) {
            return false;
        }
        if (filters.types.length && !filters.types.includes(card.dataset.type)) {
            return false;
        }
        /* dataset values are text: Number() converts them before comparing */
        if (filters.maxDays && Number(card.dataset.days) > filters.maxDays) {
            return false;
        }
        if (filters.text && !card.dataset.search.includes(filters.text)) {
            return false;
        }
        return true;
    }

    function compareCards(a, b) {
        if (sortSelect.value === "price") {
            return Number(a.dataset.price) - Number(b.dataset.price);
        }
        if (sortSelect.value === "days") {
            return Number(a.dataset.days) - Number(b.dataset.days);
        }
        return cards.indexOf(a) - cards.indexOf(b); /* Recommended: the original order */
    }

    function update() {
        const filters = {
            text: searchBox.value.trim().toLowerCase(),
            categories: checkedValues("category"),
            types: checkedValues("type"),
            maxDays: Number(daysSelect.value) || 0,
        };

        /* Appending a card that's already in the grid moves it to the end,
           so appending them in sorted order reorders them */
        const sorted = cards.slice().sort(compareCards);
        let shown = 0;
        sorted.forEach((card) => {
            card.hidden = !matches(card, filters);
            if (!card.hidden) shown += 1;
            grid.append(card);
        });

        count.textContent = shown === cards.length
            ? `${cards.length} labs`
            : `${shown} of ${cards.length} labs`;

        /* The "no results" message is built from pieces with textContent,
           never innerHTML, so search text can't run as HTML (XSS) */
        noResults.hidden = shown > 0;
        const query = searchBox.value.trim();
        if (query) {
            const strong = document.createElement("strong");
            strong.textContent = `"${query}"`;
            noResults.replaceChildren("No labs match ", strong, " with these filters. Try removing a filter.");
        } else {
            noResults.textContent = "No labs match these filters. Try removing a filter.";
        }
    }

    form.addEventListener("input", update);
    form.addEventListener("change", update);
    sortSelect.addEventListener("change", update);
    /* Pressing Enter in the search box would submit the form and reload */
    form.addEventListener("submit", (event) => event.preventDefault());
    /* "Clear filters". A plain reset would put the form back the way the
       page loaded it, so a box ticked by ?category= would come straight
       back. Instead, empty every filter by hand, and take ?category= off
       the address so a refresh doesn't tick it again. */
    form.addEventListener("reset", (event) => {
        event.preventDefault();
        form.querySelectorAll('input[type="checkbox"]').forEach((box) => {
            box.checked = false;
        });
        searchBox.value = "";
        daysSelect.value = "";
        history.replaceState(null, "", location.pathname);
        update();
    });

    update(); /* apply ?category= or ?q= from the address straight away */
});

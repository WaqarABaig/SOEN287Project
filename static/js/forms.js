/* Small helpers for the site's forms. Each one only runs if its elements are
   on the page, so this one file is loaded by every page that has a form.

   None of this is security: Flask checks every value again on the server
   (validation.py). These only make the forms nicer to use. */

document.addEventListener("DOMContentLoaded", () => {
    /* SHOW / HIDE buttons inside password boxes */
    document.querySelectorAll(".show-password").forEach((button) => {
        const input = document.getElementById(button.getAttribute("aria-controls"));
        button.addEventListener("click", () => {
            const showing = input.type === "text";
            input.type = showing ? "password" : "text";
            button.textContent = showing ? "SHOW" : "HIDE";
            /* aria-pressed tells screen readers whether the toggle is on */
            button.setAttribute("aria-pressed", String(!showing));
            input.focus();
        });
    });

    /* Clear a field's message as soon as someone fixes it
       Flask marks fields with a problem with aria-invalid="true" and puts the
       message in <p id="FIELD-error">. */
    document.querySelectorAll('[aria-invalid="true"]').forEach((input) => {
        input.addEventListener("input", () => {
            input.setAttribute("aria-invalid", "false");
            const message = document.getElementById(`${input.id}-error`);
            if (message) message.hidden = true;
        }, { once: true }); /* only needs to run the first time */
    });

    /* Put the cursor in the first field with a problem */
    const firstProblem = document.querySelector('[aria-invalid="true"]');
    if (firstProblem) firstProblem.focus();

    /* Live character count under a text box
       <textarea data-counter="details-count" maxlength="2000"> */
    document.querySelectorAll("[data-counter]").forEach((box) => {
        const counter = document.getElementById(box.dataset.counter);
        const update = () => {
            counter.textContent = `${box.value.trim().length} / ${box.maxLength}`;
        };
        box.addEventListener("input", update);
        update();
    });

    /* Live fee and payout under the lab's price box
       Only a preview: the server works out the real amounts when it saves. */
    const price = document.getElementById("price");
    const feeValue = document.getElementById("fee-value");
    const payoutValue = document.getElementById("payout-value");
    if (price && feeValue && payoutValue) {
        const feePercent = Number(price.dataset.feePercent);

        /* The same rules as dollars_to_cents() in validation.py */
        function toCents(text) {
            const cleaned = text.trim().replace(/[$,\s]/g, "");
            if (!/^\d+(\.\d{1,2})?$/.test(cleaned)) return null;
            const [whole, fraction = ""] = cleaned.split(".");
            const cents = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
            return cents > 0 && cents <= 100000 * 100 ? cents : null;
        }

        function format(cents) {
            const dollars = Math.floor(cents / 100).toLocaleString("en-CA");
            return `$${dollars}.${String(cents % 100).padStart(2, "0")}`;
        }

        function updatePayout() {
            const cents = toCents(price.value);
            if (cents === null) {
                feeValue.textContent = "—";
                payoutValue.textContent = "—";
                return;
            }
            const fee = Math.round((cents * feePercent) / 100);
            feeValue.textContent = format(fee);
            payoutValue.textContent = format(cents - fee);
        }
        price.addEventListener("input", updatePayout);
        updatePayout();
    }

    /* "Are you sure?" before something that can't be undone
       <form data-confirm="CLICK AGAIN TO WITHDRAW">: the first click only
       changes the button's words; the second click sends the form.
       Without JavaScript, the form simply sends on the first click. */
    document.querySelectorAll("form[data-confirm]").forEach((form) => {
        const button = form.querySelector('button[type="submit"]');
        form.addEventListener("submit", (event) => {
            if (form.dataset.confirmed !== "yes") {
                event.preventDefault();
                form.dataset.confirmed = "yes";
                button.textContent = form.dataset.confirm;
            }
        });
    });
});

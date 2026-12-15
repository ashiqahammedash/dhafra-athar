// Progressive enhancement: without JavaScript, all existing records remain visible.
(function () {
    "use strict";
    document.querySelectorAll("[data-filter-controls]").forEach(function (controls) {
        const list = document.getElementById(controls.dataset.filterControls);
        if (!list) return;
        const items = Array.from(list.querySelectorAll("[data-filter-item]"));
        if (!items.length) return;
        const search = controls.querySelector("[data-filter-search]");
        const status = controls.querySelector("[data-filter-status]");
        const count = controls.querySelector("[data-filter-count]");
        const clear = controls.querySelector("[data-filter-clear]");
        const empty = document.getElementById(list.dataset.filterEmpty);
        const normalize = value => value.toLowerCase().replace(/\s+/g, " ").trim();
        function update() {
            const query = normalize(search ? search.value : "");
            const terms = query ? query.split(" ") : [];
            const statuses = status && status.value ? status.value.split(" ") : [];
            let visible = 0;
            items.forEach(function (item) {
                const text = normalize(item.textContent);
                const matches = terms.every(term => text.includes(term)) &&
                    (!statuses.length || statuses.includes(item.dataset.status));
                item.hidden = !matches;
                if (matches) visible += 1;
            });
            if (count) count.textContent = `${visible} of ${items.length} shown`;
            if (empty) empty.hidden = visible !== 0;
        }
        if (search) search.addEventListener("input", update);
        if (status) status.addEventListener("change", update);
        if (clear) clear.addEventListener("click", function () {
            if (search) search.value = "";
            if (status) status.value = "";
            update();
            if (search) search.focus();
        });
        controls.hidden = false;
        update();
    });
}());

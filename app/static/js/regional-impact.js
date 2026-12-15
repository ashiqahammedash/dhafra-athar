(() => {
    const map = document.querySelector('[data-regional-map]');
    if (map) {
        const links = [...map.querySelectorAll('[data-community]')];
        const panels = [...map.querySelectorAll('[data-community-panel]')];
        const status = map.querySelector('[data-map-status]');
        const select = (id) => {
            const selected = panels.find(panel => panel.dataset.communityPanel === id);
            if (!selected) return false;
            panels.forEach(panel => { panel.hidden = panel !== selected; });
            links.forEach(link => {
                if (link.dataset.community === id) link.setAttribute('aria-current', 'true');
                else link.removeAttribute('aria-current');
            });
            if (status) status.textContent = 'Showing ' + selected.querySelector('h3').textContent;
            return true;
        };
        links.forEach(link => link.addEventListener('click', event => {
            if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
            if (select(link.dataset.community)) {
                event.preventDefault();
                if (window.innerWidth <= 760 && link.classList.contains('regional-pin')) {
                    const selected = panels.find(panel => !panel.hidden);
                    selected.scrollIntoView({block: 'nearest'});
                }
            }
        }));
        const origin = links.find(link => link.dataset.origin === 'true');
        const hash = window.location.hash.match(/^#community-(\d+)$/);
        if (!(hash && select(hash[1])) && panels.length) select(origin ? origin.dataset.community : panels[0].dataset.communityPanel);
        window.addEventListener('hashchange', () => {
            const match = window.location.hash.match(/^#community-(\d+)$/);
            if (match) select(match[1]);
        });
    }
    const print = document.querySelector('[data-print-receipt]');
    if (print) {
        print.hidden = false;
        print.addEventListener('click', () => window.print());
    }
})();

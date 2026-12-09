(() => {
    const form = document.getElementById("recipe-search-form");
    const loading = document.getElementById("generation-loading");
    let generating = false;
    let disabledButtons = [];

    form.addEventListener("submit", (event) => {
        if (generating) {
            event.preventDefault();
            return;
        }
        if (event.submitter?.getAttribute("formmethod") !== "post") {
            return;
        }

        // Zachowaj POST także po wyłączeniu przycisku z atrybutem formmethod.
        form.method = "post";
        generating = true;
        form.setAttribute("aria-busy", "true");
        disabledButtons = Array.from(document.querySelectorAll("button:not(:disabled)"));
        disabledButtons.forEach((button) => {
            button.disabled = true;
        });
        loading.showModal();
        document.getElementById("generation-loading-title").focus();
    });

    loading.addEventListener("cancel", (event) => event.preventDefault());

    // Przywróć interfejs także przy powrocie do strony z pamięci przeglądarki.
    window.addEventListener("pageshow", () => {
        generating = false;
        form.method = "get";
        form.removeAttribute("aria-busy");
        disabledButtons.forEach((button) => {
            button.disabled = false;
        });
        disabledButtons = [];
        if (loading.open) {
            loading.close();
        }
    });
})();

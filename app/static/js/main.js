
document.addEventListener("DOMContentLoaded", function () {

    const menuToggle = document.getElementById("menuToggle");
    const navigation = document.getElementById("navigation");

    if (menuToggle && navigation) {

        menuToggle.addEventListener("click", function () {

            const isOpen = navigation.classList.toggle("open");

            menuToggle.setAttribute(
                "aria-expanded",
                String(isOpen)
            );

        });

        navigation.querySelectorAll("a").forEach(function (link) {

            link.addEventListener("click", function () {

                navigation.classList.remove("open");

                menuToggle.setAttribute(
                    "aria-expanded",
                    "false"
                );

            });

        });

    }

});

document.addEventListener("DOMContentLoaded", function () {

    const quantityInput =
        document.getElementById("quantity");

    const totalValue =
        document.getElementById("totalValue");

    if (quantityInput && totalValue) {

        function updateTotal() {

            const quantity =
                Number(quantityInput.value);

            const priceFils =
                Number(quantityInput.dataset.priceFils);

            if (
                !Number.isInteger(quantity) ||
                quantity < 1 ||
                quantity > 10
            ) {

                totalValue.textContent = "Invalid quantity";
                return;

            }

            const total =
                (quantity * priceFils) / 100;

            totalValue.textContent =
                "AED " + total.toFixed(2);

        }

        quantityInput.addEventListener(
            "input",
            updateTotal
        );

        updateTotal();

    }

});
document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".source-fill[data-width]")
        .forEach(function (element) {
            const width = Number(element.dataset.width);

            if (Number.isFinite(width)) {
                element.style.width =
                    Math.max(0, Math.min(100, width)) + "%";
            }
        });
});
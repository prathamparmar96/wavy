
document.addEventListener("DOMContentLoaded", () => {

    const form = document.getElementById("resetPasswordForm");

    const passwordInput = document.getElementById("password");
    const confirmInput = document.getElementById("confirm_password");

    const checklist = document.getElementById("passwordRules");
    const strengthBox = document.getElementById("passwordStrength");
    const strengthFill = document.getElementById("strengthFill");
    const strengthLabel = document.getElementById("strengthLabel");

    const confirmError = document.getElementById("confirmPasswordError");
    const toggle = document.getElementById("passwordToggle");

    const rules = [
        { id: "length", test: value => value.length >= 8 },
        { id: "uppercase", test: value => /[A-Z]/.test(value) },
        { id: "lowercase", test: value => /[a-z]/.test(value) },
        { id: "number", test: value => /[0-9]/.test(value) },
        { id: "special", test: value => /[^A-Za-z0-9\s]/.test(value) }
    ];

    function updatePasswordStrength() {

        const value = passwordInput.value;

        checklist.hidden = !value;
        strengthBox.hidden = !value;

        let score = 0;

        rules.forEach(rule => {

            const item = checklist.querySelector(
                `[data-rule="${rule.id}"]`
            );

            const status = item.querySelector(".rule-status");
            const valid = rule.test(value);

            item.classList.toggle("valid", valid);

            const icon = document.createElement("img");

            icon.src = valid
                ? "/static/assets/check.png"
                : "/static/assets/cross.png";

            icon.alt = valid ? "Completed" : "Not completed";
            icon.width = 21;
            icon.height = 21;

            status.replaceChildren(icon);

            if (valid) score++;

        });

        strengthFill.className = "strength-fill";

        if (score <= 2) {

            strengthFill.classList.add("weak");
            strengthFill.style.width = `${Math.max(score, 1) * 20}%`;
            strengthLabel.textContent = "Weak password";

        } else if (score <= 4) {

            strengthFill.classList.add("fair");
            strengthFill.style.width = `${score * 20}%`;
            strengthLabel.textContent = "Fair password";

        } else {

            strengthFill.classList.add("strong");
            strengthFill.style.width = "100%";
            strengthLabel.textContent = "Strong password";

        }

        return score === rules.length;
    }

    function checkConfirmation() {

        if (!confirmInput.value) {
            confirmError.textContent = "";
            confirmError.hidden = true;
            return false;
        }

        if (passwordInput.value !== confirmInput.value) {
            confirmError.textContent = "Passwords do not match.";
            confirmError.hidden = false;
            return false;
        }

        confirmError.textContent = "";
        confirmError.hidden = true;

        return true;
    }

    passwordInput.addEventListener("input", () => {
        updatePasswordStrength();

        if (confirmInput.value) {
            checkConfirmation();
        }
    });

    confirmInput.addEventListener("input", checkConfirmation);

    toggle.addEventListener("click", () => {

        const showing = passwordInput.type === "password";

        passwordInput.type = showing ? "text" : "password";

        toggle.textContent = showing ? "Hide" : "Show";

        toggle.setAttribute("aria-pressed", String(showing));

        toggle.setAttribute(
            "aria-label",
            showing ? "Hide password" : "Show password"
        );

    });

    form.addEventListener("submit", event => {

        const strongPassword = updatePasswordStrength();
        const passwordsMatch = checkConfirmation();

        if (!passwordInput.value || !confirmInput.value ||
            !strongPassword || !passwordsMatch) {

            event.preventDefault();

            if (!passwordInput.value) {
                passwordInput.focus();
            } else if (!strongPassword) {
                passwordInput.focus();
            } else {
                confirmInput.focus();
            }

        }

    });

});

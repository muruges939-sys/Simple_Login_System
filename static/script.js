"use strict";

const registrationForm = document.getElementById("register-form");

if (registrationForm) {
    registrationForm.addEventListener("submit", (event) => {
        const username = document.getElementById("username").value.trim();
        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;

        if (username.length < 3 || username.length > 100) {
            event.preventDefault();
            alert("Username must be between 3 and 100 characters.");
            return;
        }

        if (email.length > 150 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
            event.preventDefault();
            alert("Please enter a valid email address.");
            return;
        }

        if (password.length < 8) {
            event.preventDefault();
            alert("Your password must be at least 8 characters long.");
        }
    });
}

// Simple client-side validation helpers

function showAlert(message) {
    alert(message);
}

// Sign up form validation
function validateSignupForm() {
    const name = document.getElementById("name").value.trim();
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;
    const confirm = document.getElementById("confirm_password").value;

    if (!name || !email || !password || !confirm) {
        showAlert("Please fill in all fields.");
        return false;
    }

    if (password.length < 6) {
        showAlert("Password must be at least 6 characters.");
        return false;
    }

    if (password !== confirm) {
        showAlert("Passwords do not match.");
        return false;
    }

    return true;
}

// Login form validation
function validateLoginForm() {
    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    if (!email || !password) {
        showAlert("Please enter both email and password.");
        return false;
    }
    return true;
}

// Prediction form validation
function validatePredictForm() {
    const sleep = parseFloat(document.getElementById("sleep_hours").value);
    const study = parseFloat(document.getElementById("study_hours").value);
    const screen = parseFloat(document.getElementById("screen_time").value);
    const exercise = document.getElementById("exercise").value;
    const water = parseFloat(document.getElementById("water_intake").value);
    const mood = parseInt(document.getElementById("mood_level").value, 10);

    if (isNaN(sleep) || isNaN(study) || isNaN(screen) || isNaN(water) || isNaN(mood)) {
        showAlert("Please fill in all numeric fields.");
        return false;
    }

    if (!exercise) {
        showAlert("Please select whether you exercise.");
        return false;
    }

    if (sleep < 0 || sleep > 24 || study < 0 || study > 24 || screen < 0 || screen > 24) {
        showAlert("Hours must be between 0 and 24.");
        return false;
    }

    if (water < 0 || water > 10) {
        showAlert("Please enter a realistic water intake between 0 and 10 liters.");
        return false;
    }

    if (mood < 1 || mood > 10) {
        showAlert("Mood level must be between 1 and 10.");
        return false;
    }

    return true;
}

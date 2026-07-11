const API_BASE_URL = "http://localhost:8000/api";

// Simple UI Toast Notification System
function showToast(message, type = "success") {
    // Remove existing toast container if not present
    let container = document.getElementById("toast-container");
    if (!container) {
        container = document.createElement("div");
        container.id = "toast-container";
        container.style.position = "fixed";
        container.style.bottom = "20px";
        container.style.right = "20px";
        container.style.zIndex = "9999";
        container.style.display = "flex";
        container.style.flexDirection = "column";
        container.style.gap = "10px";
        document.body.appendChild(container);
    }

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.innerText = message;
    
    // Style Toast
    toast.style.background = type === "success" ? "linear-gradient(135deg, #0D9488, #14B8A6)" : "linear-gradient(135deg, #E11D48, #F43F5E)";
    toast.style.color = "white";
    toast.style.padding = "12px 24px";
    toast.style.borderRadius = "8px";
    toast.style.fontWeight = "500";
    toast.style.boxShadow = "0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -4px rgba(0, 0, 0, 0.1)";
    toast.style.minWidth = "200px";
    toast.style.transform = "translateY(20px)";
    toast.style.opacity = "0";
    toast.style.transition = "all 0.3s cubic-bezier(0.4, 0, 0.2, 1)";
    
    container.appendChild(toast);

    // Trigger animation
    setTimeout(() => {
        toast.style.transform = "translateY(0)";
        toast.style.opacity = "1";
    }, 10);

    // Fade out and remove
    setTimeout(() => {
        toast.style.transform = "translateY(-20px)";
        toast.style.opacity = "0";
        setTimeout(() => {
            toast.remove();
        }, 300);
    }, 4000);
}

// Global fetch wrapper with automatic JWT token attachment
async function apiFetch(endpoint, options = {}) {
    const url = `${API_BASE_URL}/${endpoint}`;
    
    // Setup headers
    const headers = options.headers || {};
    const token = localStorage.getItem("token");
    
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }
    
    // Do not set Content-Type header if sending FormData (Multipart file upload)
    if (!(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }

    const fetchOptions = {
        ...options,
        headers
    };

    try {
        const response = await fetch(url, fetchOptions);
        
        // Handle 401/403 auth issues (except on login page)
        if ((response.status === 401 || response.status === 403) && !window.location.pathname.includes("login.html")) {
            const data = await response.json().catch(() => ({}));
            if (response.status === 403 && data.error && data.error.includes("blocked")) {
                showToast(data.error, "error");
            } else {
                showToast("Session expired. Please log in again.", "error");
            }
            localStorage.clear();
            setTimeout(() => {
                window.location.href = "login.html";
            }, 1500);
            return null;
        }

        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
            throw new Error(data.error || data.detail || "Something went wrong");
        }
        return data;
    } catch (error) {
        showToast(error.message, "error");
        throw error;
    }
}

// Redirect helpers based on role authentication
function checkAuth(requiredRole = null) {
    const token = localStorage.getItem("token");
    const user = JSON.parse(localStorage.getItem("user") || "null");

    if (!token || !user) {
        localStorage.clear();
        window.location.href = "login.html";
        return false;
    }

    if (requiredRole && user.role !== requiredRole) {
        showToast("Access Denied.", "error");
        setTimeout(() => {
            if (user.role === "admin") {
                window.location.href = "admin.html";
            } else {
                window.location.href = "index.html";
            }
        }, 1000);
        return false;
    }
    return true;
}

// Check logged in state (non-blocking, useful for navbar)
function getUser() {
    const user = localStorage.getItem("user");
    return user ? JSON.parse(user) : null;
}

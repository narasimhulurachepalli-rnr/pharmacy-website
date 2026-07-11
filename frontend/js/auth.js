// Login Handler
async function loginUser(email, password) {
    try {
        const data = await apiFetch("login", {
            method: "POST",
            body: JSON.stringify({ email, password })
        });
        if (data && data.token) {
            localStorage.setItem("token", data.token);
            localStorage.setItem("user", JSON.stringify(data.user));
            showToast("Welcome back!", "success");
            setTimeout(() => {
                if (data.user.role === "admin") {
                    window.location.href = "admin.html";
                } else {
                    window.location.href = "index.html";
                }
            }, 1000);
        }
    } catch (err) {
        console.error("Login Error:", err);
    }
}

// Register Handler
async function registerUser(name, email, phone, password, address) {
    try {
        const data = await apiFetch("register", {
            method: "POST",
            body: JSON.stringify({ name, email, phone, password, address })
        });
        if (data && data.token) {
            localStorage.setItem("token", data.token);
            localStorage.setItem("user", JSON.stringify(data.user));
            showToast("Registration successful!", "success");
            setTimeout(() => {
                window.location.href = "index.html";
            }, 1000);
        }
    } catch (err) {
        console.error("Registration Error:", err);
    }
}

// Logout Handler
async function logoutUser() {
    try {
        await apiFetch("logout", { method: "POST" }).catch(() => {});
    } finally {
        localStorage.clear();
        showToast("Logged out successfully.", "success");
        setTimeout(() => {
            window.location.href = "login.html";
        }, 1000);
    }
}

// Profile Page Handlers
async function initProfilePage() {
    if (!checkAuth()) return;
    
    // Set Header profile options
    updateHeaderNav();

    await fetchAndRenderProfile();
    await fetchAndRenderOrderHistory();
}

async function fetchAndRenderProfile() {
    try {
        const user = await apiFetch("profile");
        if (user) {
            document.getElementById("profile-name").value = user.name || "";
            document.getElementById("profile-email").value = user.email || "";
            document.getElementById("profile-phone").value = user.phone || "";
            document.getElementById("profile-address").value = user.address || "";
        }
    } catch (err) {
        console.error("Error loading profile:", err);
    }
}

async function updateProfileDetails(e) {
    e.preventDefault();
    const name = document.getElementById("profile-name").value;
    const phone = document.getElementById("profile-phone").value;
    const address = document.getElementById("profile-address").value;
    const password = document.getElementById("profile-new-password").value;

    const payload = { name, phone, address };
    if (password) {
        payload.password = password;
    }

    try {
        const updated = await apiFetch("profile", {
            method: "PUT",
            body: JSON.stringify(payload)
        });
        if (updated) {
            localStorage.setItem("user", JSON.stringify(updated));
            showToast("Profile updated successfully!", "success");
            document.getElementById("profile-new-password").value = "";
        }
    } catch (err) {
        console.error("Error updating profile:", err);
    }
}

async function fetchAndRenderOrderHistory() {
    const listContainer = document.getElementById("order-history-list");
    if (!listContainer) return;

    listContainer.innerHTML = `<tr><td colspan="6" class="text-center">Loading orders...</td></tr>`;

    try {
        const orders = await apiFetch("orders");
        if (!orders || orders.length === 0) {
            listContainer.innerHTML = `<tr><td colspan="6" class="text-center">No orders found.</td></tr>`;
            return;
        }

        listContainer.innerHTML = "";
        orders.forEach(order => {
            const dateStr = new Date(order.createdAt).toLocaleDateString(undefined, {
                year: 'numeric', month: 'short', day: 'numeric',
                hour: '2-digit', minute: '2-digit'
            });

            // Map status classes
            let statusBadgeClass = "badge-pending";
            if (order.status === "Dispatched") statusBadgeClass = "badge-dispatched";
            else if (order.status === "Delivered") statusBadgeClass = "badge-delivered";
            else if (order.status === "Cancelled") statusBadgeClass = "badge-cancelled";

            let itemsSummary = order.items.map(item => `${item.medicineName} x ${item.quantity}`).join("<br>");

            // Cancel action if Pending
            let cancelBtn = "";
            if (order.status === "Pending") {
                cancelBtn = `<button onclick="cancelCustomerOrder('${order.id}')" class="btn btn-danger btn-sm">Cancel</button>`;
            }

            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><strong>#${order.id.slice(-6)}</strong></td>
                <td>${dateStr}</td>
                <td>${itemsSummary}</td>
                <td><strong>₹${order.totalAmount}</strong></td>
                <td><span class="badge ${statusBadgeClass}">${order.status}</span></td>
                <td>${cancelBtn || "-"}</td>
            `;
            listContainer.appendChild(tr);
        });
    } catch (err) {
        listContainer.innerHTML = `<tr><td colspan="6" class="text-center text-danger">Error loading orders.</td></tr>`;
        console.error("Error loading order history:", err);
    }
}

async function cancelCustomerOrder(orderId) {
    if (!confirm("Are you sure you want to cancel this order?")) return;
    try {
        const res = await apiFetch(`orders/${orderId}`, {
            method: "PUT",
            body: JSON.stringify({ status: "Cancelled" })
        });
        if (res) {
            showToast("Order cancelled successfully.", "success");
            fetchAndRenderOrderHistory();
        }
    } catch (err) {
        console.error("Error cancelling order:", err);
    }
}

// Navbar authentication state rendering logic
function updateHeaderNav() {
    const user = getUser();
    const navRight = document.getElementById("nav-right");
    if (!navRight) return;

    if (user) {
        let adminLink = "";
        if (user.role === "admin") {
            adminLink = `<a href="admin.html" class="nav-link admin-glow">Dashboard</a>`;
        }

        navRight.innerHTML = `
            ${adminLink}
            <a href="profile.html" class="nav-link user-profile-link"><i class="fas fa-user-circle"></i> ${user.name}</a>
            <button onclick="logoutUser()" class="btn btn-outline nav-btn">Logout</button>
        `;
    } else {
        navRight.innerHTML = `
            <a href="login.html" class="nav-link">Login</a>
            <a href="login.html?tab=register" class="btn btn-primary nav-btn">Register</a>
        `;
    }
}

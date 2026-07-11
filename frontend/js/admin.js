let adminMedicines = [];
let adminCategories = [];
let editingMedicineId = null;
let editingCategoryId = null;

// Initialize admin panel
async function initAdminPanel() {
    if (!checkAuth("admin")) return;
    
    // Sidebar Navigation
    const links = document.querySelectorAll(".sidebar-link");
    links.forEach(link => {
        link.onclick = (e) => {
            e.preventDefault();
            const tabId = link.getAttribute("data-tab");
            switchTab(tabId);
        };
    });

    // Default tab
    switchTab("dashboard");
}

function switchTab(tabId) {
    const sections = document.querySelectorAll(".admin-section");
    sections.forEach(section => {
        if (section.id === `${tabId}-section`) {
            section.classList.remove("hidden");
        } else {
            section.classList.add("hidden");
        }
    });

    const links = document.querySelectorAll(".sidebar-link");
    links.forEach(link => {
        if (link.getAttribute("data-tab") === tabId) {
            link.classList.add("active");
        } else {
            link.classList.remove("active");
        }
    });

    // Load corresponding tab data
    if (tabId === "dashboard") loadDashboardData();
    else if (tabId === "medicines") loadMedicinesTab();
    else if (tabId === "categories") loadCategoriesTab();
    else if (tabId === "users") loadUsersTab();
    else if (tabId === "orders") loadOrdersTab();
}

// ==========================================
// 1. DASHBOARD TAB
// ==========================================

async function loadDashboardData() {
    try {
        const stats = await apiFetch("dashboard");
        if (stats) {
            document.getElementById("stat-total-revenue").innerText = `₹${stats.totalRevenue.toFixed(2)}`;
            document.getElementById("stat-medicines").innerText = stats.totalMedicines;
            document.getElementById("stat-orders").innerText = stats.totalOrders;
            document.getElementById("stat-users").innerText = stats.totalUsers;
            document.getElementById("stat-low-stock").innerText = stats.lowStockMedicinesCount;
        }

        // Draw revenue chart
        await drawRevenueChart();

        // Load recent orders and low stock tables
        await loadDashboardRecentOrders();
        await loadDashboardLowStock();
    } catch (err) {
        console.error("Error loading dashboard stats:", err);
    }
}

async function drawRevenueChart() {
    const canvas = document.getElementById("revenue-chart");
    if (!canvas) return;

    try {
        const data = await apiFetch("dashboard/revenue");
        if (!data || data.length === 0) return;

        const ctx = canvas.getContext("2d");
        
        // Make canvas sharp on Retina displays
        const dpr = window.devicePixelRatio || 1;
        const rect = canvas.getBoundingClientRect();
        canvas.width = rect.width * dpr;
        canvas.height = rect.height * dpr;
        ctx.scale(dpr, dpr);

        const width = rect.width;
        const height = rect.height;

        // Clear canvas
        ctx.clearRect(0, 0, width, height);

        // Chart calculations
        const padding = { top: 20, right: 20, bottom: 30, left: 50 };
        const chartWidth = width - padding.left - padding.right;
        const chartHeight = height - padding.top - padding.bottom;

        const maxRevenue = Math.max(...data.map(d => d.revenue), 100);
        
        // Draw grid lines
        ctx.strokeStyle = "#E2E8F0";
        ctx.lineWidth = 1;
        ctx.fillStyle = "#94A3B8";
        ctx.font = "10px Outfit, sans-serif";
        ctx.textAlign = "right";

        for (let i = 0; i <= 4; i++) {
            const yVal = (maxRevenue / 4) * i;
            const y = padding.top + chartHeight - (chartHeight * (i / 4));
            
            // Grid line
            ctx.beginPath();
            ctx.moveTo(padding.left, y);
            ctx.lineTo(width - padding.right, y);
            ctx.stroke();

            // Label
            ctx.fillText(`₹${Math.round(yVal)}`, padding.left - 10, y + 4);
        }

        // Plot points
        const points = data.map((d, index) => {
            const x = padding.left + (chartWidth * (index / (data.length - 1)));
            const y = padding.top + chartHeight - (chartHeight * (d.revenue / maxRevenue));
            return { x, y, val: d.revenue, date: d.date };
        });

        // Draw Area under Line
        if (points.length > 0) {
            ctx.beginPath();
            ctx.moveTo(points[0].x, padding.top + chartHeight);
            points.forEach(p => ctx.lineTo(p.x, p.y));
            ctx.lineTo(points[points.length - 1].x, padding.top + chartHeight);
            ctx.closePath();
            
            // Gradient fill
            const gradient = ctx.createLinearGradient(0, padding.top, 0, padding.top + chartHeight);
            gradient.addColorStop(0, "rgba(13, 148, 136, 0.3)");
            gradient.addColorStop(1, "rgba(13, 148, 136, 0.0)");
            ctx.fillStyle = gradient;
            ctx.fill();
        }

        // Draw Line
        ctx.beginPath();
        ctx.strokeStyle = "#0D9488";
        ctx.lineWidth = 3;
        points.forEach((p, i) => {
            if (i === 0) ctx.moveTo(p.x, p.y);
            else ctx.lineTo(p.x, p.y);
        });
        ctx.stroke();

        // Draw Points & Labels
        ctx.textAlign = "center";
        ctx.fillStyle = "#475569";
        points.forEach((p, i) => {
            // Circle
            ctx.beginPath();
            ctx.arc(p.x, p.y, 5, 0, Math.PI * 2);
            ctx.fillStyle = "#0D9488";
            ctx.fill();
            ctx.strokeStyle = "white";
            ctx.lineWidth = 2;
            ctx.stroke();

            // X-axis label (format date to MM/DD)
            const dateObj = new Date(p.date);
            const dateStr = `${dateObj.getMonth() + 1}/${dateObj.getDate()}`;
            ctx.fillStyle = "#94A3B8";
            ctx.fillText(dateStr, p.x, padding.top + chartHeight + 18);
        });

    } catch (err) {
        console.error("Error drawing chart:", err);
    }
}

async function loadDashboardRecentOrders() {
    const list = document.getElementById("dash-recent-orders-list");
    if (!list) return;

    list.innerHTML = `<tr><td colspan="5" class="text-center">Loading...</td></tr>`;

    try {
        const orders = await apiFetch("dashboard/recent-orders");
        list.innerHTML = "";
        
        if (orders.length === 0) {
            list.innerHTML = `<tr><td colspan="5" class="text-center py-4 text-slate-400">No orders.</td></tr>`;
            return;
        }

        orders.forEach(order => {
            const tr = document.createElement("tr");
            let itemsSummary = order.items.map(item => `${item.medicineName} x ${item.quantity}`).join(", ");
            const dateStr = new Date(order.createdAt).toLocaleDateString(undefined, { month: "short", day: "numeric" });
            
            tr.innerHTML = `
                <td><strong>#${order.id.slice(-6)}</strong></td>
                <td>${order.customerName}</td>
                <td>${itemsSummary}</td>
                <td>₹${order.totalAmount}</td>
                <td><span class="badge badge-pending">${order.status}</span></td>
            `;
            list.appendChild(tr);
        });
    } catch (err) {
        console.error("Error loading dashboard recent orders:", err);
    }
}

async function loadDashboardLowStock() {
    const list = document.getElementById("dash-low-stock-list");
    if (!list) return;

    list.innerHTML = `<tr><td colspan="4" class="text-center">Loading...</td></tr>`;

    try {
        const medicines = await apiFetch("dashboard/low-stock");
        list.innerHTML = "";
        
        if (medicines.length === 0) {
            list.innerHTML = `<tr><td colspan="4" class="text-center py-4 text-emerald-600 font-medium">All medicines have healthy stock!</td></tr>`;
            return;
        }

        medicines.forEach(med => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><strong>${med.medicineName}</strong></td>
                <td>${med.brand}</td>
                <td>${med.category}</td>
                <td class="text-rose-500 font-bold">${med.stock} left</td>
            `;
            list.appendChild(tr);
        });
    } catch (err) {
        console.error("Error loading dashboard low stock:", err);
    }
}

// ==========================================
// 2. MEDICINES TAB
// ==========================================

async function loadMedicinesTab() {
    const list = document.getElementById("admin-medicines-list");
    const categorySelect = document.getElementById("med-category-select");

    if (!list) return;
    list.innerHTML = `<tr><td colspan="7" class="text-center">Loading medicines...</td></tr>`;

    try {
        // Load Categories first for Add/Edit selectors
        adminCategories = await apiFetch("categories");
        if (categorySelect) {
            categorySelect.innerHTML = `<option value="">Select Category</option>`;
            adminCategories.forEach(cat => {
                categorySelect.innerHTML += `<option value="${cat.categoryName}">${cat.categoryName}</option>`;
            });
        }

        adminMedicines = await apiFetch("medicines");
        list.innerHTML = "";

        if (adminMedicines.length === 0) {
            list.innerHTML = `<tr><td colspan="7" class="text-center py-4">No medicines found.</td></tr>`;
            return;
        }

        adminMedicines.forEach(med => {
            const tr = document.createElement("tr");
            const fallbackImg = "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?q=80&w=300&auto=format&fit=crop";
            let imgUrl = med.image || fallbackImg;
            if (imgUrl.startsWith("/media/")) {
                imgUrl = `http://localhost:8000${imgUrl}`;
            }

            tr.innerHTML = `
                <td><img src="${imgUrl}" alt="${med.medicineName}" class="w-10 h-10 object-cover rounded-md" onerror="this.src='${fallbackImg}'"></td>
                <td><strong>${med.medicineName}</strong><br><span class="text-xs text-slate-400">${med.brand}</span></td>
                <td>${med.category}</td>
                <td>₹${med.price}</td>
                <td class="${med.stock <= 15 ? 'text-rose-500 font-bold' : ''}">${med.stock}</td>
                <td>${med.manufacturer || "-"}</td>
                <td>
                    <div class="flex gap-2">
                        <button onclick="openMedicineModal('${med.id}')" class="btn btn-outline btn-sm"><i class="fas fa-edit"></i></button>
                        <button onclick="deleteMedicine('${med.id}')" class="btn btn-danger btn-sm"><i class="fas fa-trash-alt"></i></button>
                    </div>
                </td>
            `;
            list.appendChild(tr);
        });
    } catch (err) {
        console.error("Error loading medicines in admin:", err);
    }
}

function openMedicineModal(medId = null) {
    editingMedicineId = medId;
    const modal = document.getElementById("medicine-modal");
    const title = document.getElementById("med-modal-title");
    
    // Clear forms
    document.getElementById("medicine-form").reset();
    document.getElementById("med-image-file").value = "";
    
    if (medId) {
        title.innerText = "Edit Medicine";
        const med = adminMedicines.find(m => m.id === medId);
        if (med) {
            document.getElementById("med-name").value = med.medicineName || "";
            document.getElementById("med-brand").value = med.brand || "";
            document.getElementById("med-category-select").value = med.category || "";
            document.getElementById("med-price").value = med.price || 0;
            document.getElementById("med-stock").value = med.stock || 0;
            document.getElementById("med-desc").value = med.description || "";
            document.getElementById("med-expiry").value = med.expiryDate || "";
            document.getElementById("med-manufacturer").value = med.manufacturer || "";
            document.getElementById("med-image-url").value = med.image || "";
        }
    } else {
        title.innerText = "Add Medicine";
    }
    
    modal.classList.add("open");
}

function closeMedicineModal() {
    document.getElementById("medicine-modal").classList.remove("open");
}

async function saveMedicine(e) {
    e.preventDefault();
    
    const form = document.getElementById("medicine-form");
    const formData = new FormData();

    // Check if files selected
    const fileInput = document.getElementById("med-image-file");
    if (fileInput.files.length > 0) {
        formData.append("image", fileInput.files[0]);
    } else {
        formData.append("image", document.getElementById("med-image-url").value);
    }

    formData.append("medicineName", document.getElementById("med-name").value);
    formData.append("brand", document.getElementById("med-brand").value);
    formData.append("category", document.getElementById("med-category-select").value);
    formData.append("price", document.getElementById("med-price").value);
    formData.append("stock", document.getElementById("med-stock").value);
    formData.append("description", document.getElementById("med-desc").value);
    formData.append("expiryDate", document.getElementById("med-expiry").value);
    formData.append("manufacturer", document.getElementById("med-manufacturer").value);

    try {
        let res;
        if (editingMedicineId) {
            // PUT
            res = await apiFetch(`medicines/${editingMedicineId}`, {
                method: "PUT",
                body: formData
            });
            if (res) showToast("Medicine updated successfully!", "success");
        } else {
            // POST
            res = await apiFetch("medicines", {
                method: "POST",
                body: formData
            });
            if (res) showToast("Medicine added successfully!", "success");
        }

        closeMedicineModal();
        loadMedicinesTab();
    } catch (err) {
        console.error("Error saving medicine:", err);
    }
}

async function deleteMedicine(medId) {
    if (!confirm("Are you sure you want to delete this medicine?")) return;

    try {
        const res = await apiFetch(`medicines/${medId}`, {
            method: "DELETE"
        });
        if (res) {
            showToast("Medicine deleted successfully.", "success");
            loadMedicinesTab();
        }
    } catch (err) {
        console.error("Error deleting medicine:", err);
    }
}

// ==========================================
// 3. CATEGORIES TAB
// ==========================================

async function loadCategoriesTab() {
    const list = document.getElementById("admin-categories-list");
    if (!list) return;

    list.innerHTML = `<tr><td colspan="3" class="text-center">Loading categories...</td></tr>`;

    try {
        adminCategories = await apiFetch("categories");
        list.innerHTML = "";

        if (adminCategories.length === 0) {
            list.innerHTML = `<tr><td colspan="3" class="text-center py-4">No categories found.</td></tr>`;
            return;
        }

        adminCategories.forEach(cat => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td><strong>${cat.categoryName}</strong></td>
                <td>${cat.description || "No description"}</td>
                <td>
                    <div class="flex gap-2">
                        <button onclick="openCategoryModal('${cat.id}')" class="btn btn-outline btn-sm"><i class="fas fa-edit"></i></button>
                        <button onclick="deleteCategory('${cat.id}')" class="btn btn-danger btn-sm"><i class="fas fa-trash-alt"></i></button>
                    </div>
                </td>
            `;
            list.appendChild(tr);
        });
    } catch (err) {
        console.error("Error loading categories in admin:", err);
    }
}

function openCategoryModal(catId = null) {
    editingCategoryId = catId;
    const modal = document.getElementById("category-modal");
    const title = document.getElementById("cat-modal-title");

    document.getElementById("category-form").reset();

    if (catId) {
        title.innerText = "Edit Category";
        const cat = adminCategories.find(c => c.id === catId);
        if (cat) {
            document.getElementById("cat-name").value = cat.categoryName || "";
            document.getElementById("cat-desc").value = cat.description || "";
        }
    } else {
        title.innerText = "Add Category";
    }

    modal.classList.add("open");
}

function closeCategoryModal() {
    document.getElementById("category-modal").classList.remove("open");
}

async function saveCategory(e) {
    e.preventDefault();
    const categoryName = document.getElementById("cat-name").value;
    const description = document.getElementById("cat-desc").value;

    try {
        let res;
        if (editingCategoryId) {
            res = await apiFetch(`categories/${editingCategoryId}`, {
                method: "PUT",
                body: JSON.stringify({ categoryName, description })
            });
            if (res) showToast("Category updated successfully!", "success");
        } else {
            res = await apiFetch("categories", {
                method: "POST",
                body: JSON.stringify({ categoryName, description })
            });
            if (res) showToast("Category created successfully!", "success");
        }

        closeCategoryModal();
        loadCategoriesTab();
    } catch (err) {
        console.error("Error saving category:", err);
    }
}

async function deleteCategory(catId) {
    if (!confirm("Are you sure you want to delete this category? All medicines in this category might be affected.")) return;

    try {
        const res = await apiFetch(`categories/${catId}`, {
            method: "DELETE"
        });
        if (res) {
            showToast("Category deleted.", "success");
            loadCategoriesTab();
        }
    } catch (err) {
        console.error("Error deleting category:", err);
    }
}

// ==========================================
// 4. USERS TAB
// ==========================================

async function loadUsersTab() {
    const list = document.getElementById("admin-users-list");
    if (!list) return;

    list.innerHTML = `<tr><td colspan="6" class="text-center">Loading users...</td></tr>`;

    try {
        const users = await apiFetch("users");
        list.innerHTML = "";

        if (users.length === 0) {
            list.innerHTML = `<tr><td colspan="6" class="text-center py-4">No customers registered yet.</td></tr>`;
            return;
        }

        users.forEach(user => {
            const tr = document.createElement("tr");
            const dateStr = new Date(user.createdAt).toLocaleDateString();
            
            // Action button based on active status
            const statusBtn = user.isActive
                ? `<button onclick="toggleUserActiveStatus('${user.id}', false)" class="btn btn-warning btn-sm">Block</button>`
                : `<button onclick="toggleUserActiveStatus('${user.id}', true)" class="btn btn-success btn-sm">Activate</button>`;

            tr.innerHTML = `
                <td><strong>${user.name}</strong></td>
                <td>${user.email}</td>
                <td>${user.phone || "-"}</td>
                <td>${user.address || "-"}</td>
                <td>
                    <span class="badge ${user.isActive ? 'badge-delivered' : 'badge-cancelled'}">
                        ${user.isActive ? 'Active' : 'Blocked'}
                    </span>
                </td>
                <td>
                    <div class="flex gap-2">
                        ${statusBtn}
                        <button onclick="deleteUser('${user.id}')" class="btn btn-danger btn-sm"><i class="fas fa-trash-alt"></i></button>
                    </div>
                </td>
            `;
            list.appendChild(tr);
        });
    } catch (err) {
        console.error("Error loading users:", err);
    }
}

async function toggleUserActiveStatus(userId, status) {
    const actionText = status ? "activate" : "block";
    if (!confirm(`Are you sure you want to ${actionText} this user?`)) return;

    try {
        const res = await apiFetch(`users/${userId}/status`, {
            method: "PUT",
            body: JSON.stringify({ isActive: status })
        });
        if (res) {
            showToast(`User account ${status ? 'activated' : 'blocked'} successfully.`, "success");
            loadUsersTab();
        }
    } catch (err) {
        console.error("Error updating user status:", err);
    }
}

async function deleteUser(userId) {
    if (!confirm("Are you sure you want to delete this user permanently? This cannot be undone.")) return;

    try {
        const res = await apiFetch(`users/${userId}`, {
            method: "DELETE"
        });
        if (res) {
            showToast("User account deleted permanently.", "success");
            loadUsersTab();
        }
    } catch (err) {
        console.error("Error deleting user:", err);
    }
}

// ==========================================
// 5. ORDERS TAB
// ==========================================

async function loadOrdersTab() {
    const list = document.getElementById("admin-orders-list");
    if (!list) return;

    list.innerHTML = `<tr><td colspan="7" class="text-center">Loading orders...</td></tr>`;

    try {
        const orders = await apiFetch("orders");
        list.innerHTML = "";

        if (orders.length === 0) {
            list.innerHTML = `<tr><td colspan="7" class="text-center py-4">No orders placed yet.</td></tr>`;
            return;
        }

        orders.forEach(order => {
            const tr = document.createElement("tr");
            const dateStr = new Date(order.createdAt).toLocaleDateString(undefined, {
                month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
            });

            const itemsSummary = order.items.map(item => `${item.medicineName} x ${item.quantity}`).join("<br>");

            // Status updates dropdown
            const statuses = ["Pending", "Dispatched", "Delivered", "Cancelled"];
            let dropdownOptions = "";
            statuses.forEach(s => {
                dropdownOptions += `<option value="${s}" ${order.status === s ? 'selected' : ''}>${s}</option>`;
            });

            tr.innerHTML = `
                <td><strong>#${order.id.slice(-6)}</strong></td>
                <td><strong>${order.customerName}</strong></td>
                <td>${itemsSummary}</td>
                <td><strong>₹${order.totalAmount}</strong></td>
                <td>${dateStr}</td>
                <td>
                    <select onchange="updateOrderStatus('${order.id}', this.value)" class="form-control text-sm font-semibold py-1 px-2 border rounded-md">
                        ${dropdownOptions}
                    </select>
                </td>
                <td>
                    <button onclick="deleteOrder('${order.id}')" class="btn btn-danger btn-sm"><i class="fas fa-trash-alt"></i></button>
                </td>
            `;
            list.appendChild(tr);
        });
    } catch (err) {
        console.error("Error loading orders in admin:", err);
    }
}

async function updateOrderStatus(orderId, status) {
    try {
        const res = await apiFetch(`orders/${orderId}`, {
            method: "PUT",
            body: JSON.stringify({ status })
        });
        if (res) {
            showToast("Order status updated successfully.", "success");
            // If they change status, it could affect revenue, so let's reload
            loadOrdersTab();
        }
    } catch (err) {
        console.error("Error updating order status:", err);
        loadOrdersTab(); // Reset state on UI in case of failure
    }
}

async function deleteOrder(orderId) {
    if (!confirm("Are you sure you want to delete this order document permanently?")) return;

    try {
        const res = await apiFetch(`orders/${orderId}`, {
            method: "DELETE"
        });
        if (res) {
            showToast("Order record deleted.", "success");
            loadOrdersTab();
        }
    } catch (err) {
        console.error("Error deleting order:", err);
    }
}

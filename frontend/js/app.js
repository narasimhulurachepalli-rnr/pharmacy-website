let medicinesList = [];
let selectedCategory = "";
let searchQuery = "";
let minPrice = 0;
let maxPrice = 1000;
let sortBy = "name_asc";

// Initialize Page
async function initStorefront() {
    updateHeaderNav();
    await loadCategories();
    await loadMedicines();
    
    // Sync cart contents only if user is logged in
    const user = getUser();
    if (user && user.role === "customer") {
        await syncCart();
    } else {
        updateCartBadge(0);
    }
}

// Category Loader
async function loadCategories() {
    const filterContainer = document.getElementById("category-filters");
    if (!filterContainer) return;

    try {
        const categories = await apiFetch("categories");
        filterContainer.innerHTML = `
            <button class="filter-pill active" onclick="filterByCategory('')">All</button>
        `;
        categories.forEach(cat => {
            const btn = document.createElement("button");
            btn.className = "filter-pill";
            btn.innerText = cat.categoryName;
            btn.onclick = () => filterByCategory(cat.categoryName);
            filterContainer.appendChild(btn);
        });
    } catch (err) {
        console.error("Error loading categories:", err);
    }
}

// Medicine Loader
async function loadMedicines() {
    const container = document.getElementById("medicines-container");
    if (!container) return;

    container.innerHTML = `<div class="col-span-full text-center py-12"><div class="spinner"></div><p class="mt-4 text-slate-500">Loading medicines...</p></div>`;

    try {
        // Construct query parameters
        let params = new URLSearchParams();
        if (selectedCategory) params.append("category", selectedCategory);
        if (searchQuery) params.append("q", searchQuery);
        params.append("minPrice", minPrice);
        params.append("maxPrice", maxPrice);
        params.append("sortBy", sortBy);

        medicinesList = await apiFetch(`medicines?${params.toString()}`);
        renderMedicines(medicinesList);
    } catch (err) {
        container.innerHTML = `<p class="col-span-full text-center text-rose-500 py-12">Failed to load medicines. Please refresh the page.</p>`;
        console.error("Error loading medicines:", err);
    }
}

// Render medicines to DOM
function renderMedicines(medicines) {
    const container = document.getElementById("medicines-container");
    if (!container) return;

    if (medicines.length === 0) {
        container.innerHTML = `
            <div class="col-span-full text-center py-16">
                <i class="fas fa-prescription-bottle-alt text-4xl text-slate-300 mb-4"></i>
                <p class="text-slate-500 font-medium">No medicines found matching your selection.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = "";
    medicines.forEach(med => {
        const div = document.createElement("div");
        div.className = "medicine-card card shadow-sm hover-grow flex flex-column justify-between";

        const stockStatus = med.stock <= 0 
            ? `<span class="badge badge-cancelled">Out of Stock</span>`
            : med.stock <= 15
                ? `<span class="badge badge-dispatched">Low Stock (${med.stock})</span>`
                : `<span class="badge badge-delivered">In Stock (${med.stock})</span>`;

        const fallbackImg = "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?q=80&w=300&auto=format&fit=crop";
        // Check if med.image starts with /media or is absolute URL
        let imgUrl = med.image || fallbackImg;
        if (imgUrl.startsWith("/media/")) {
            imgUrl = `http://localhost:8000${imgUrl}`;
        }

        const isOutOfStock = med.stock <= 0;
        
        div.innerHTML = `
            <div class="med-image-wrapper">
                <img src="${imgUrl}" alt="${med.medicineName}" onerror="this.src='${fallbackImg}'">
                <div class="med-tag">${med.brand}</div>
            </div>
            <div class="p-6 flex-grow flex flex-column justify-between">
                <div>
                    <div class="flex justify-between items-center mb-2">
                        <span class="text-xs font-semibold text-slate-400 uppercase tracking-wide">${med.category}</span>
                        ${stockStatus}
                    </div>
                    <h3 class="text-lg font-bold text-slate-800 mb-1">${med.medicineName}</h3>
                    <p class="text-sm text-slate-500 line-clamp-2 mb-4">${med.description || "No description available."}</p>
                </div>
                <div>
                    <div class="flex justify-between items-center mb-4">
                        <span class="text-2xl font-extrabold text-slate-900">₹${med.price}</span>
                        <span class="text-xs text-slate-400">By ${med.manufacturer || "N/A"}</span>
                    </div>
                    <button 
                        onclick="addToCart('${med.id}', 1)" 
                        class="btn btn-primary w-full flex justify-center items-center gap-2" 
                        ${isOutOfStock ? "disabled" : ""}
                    >
                        <i class="fas fa-shopping-cart"></i> 
                        ${isOutOfStock ? "Out of Stock" : "Add to Cart"}
                    </button>
                </div>
            </div>
        `;
        container.appendChild(div);
    });
}

// Filter Event triggers
function filterByCategory(category) {
    selectedCategory = category;
    
    // Update active state in pills
    const pills = document.querySelectorAll("#category-filters button");
    pills.forEach(pill => {
        if (pill.innerText === (category || "All")) {
            pill.classList.add("active");
        } else {
            pill.classList.remove("active");
        }
    });

    loadMedicines();
}

function handleSearch(val) {
    searchQuery = val.trim();
    loadMedicines();
}

function handlePriceFilter(min, max) {
    minPrice = min;
    maxPrice = max;
    document.getElementById("price-range-label").innerText = `₹${min} - ₹${max}`;
    loadMedicines();
}

function handleSortChange(sort) {
    sortBy = sort;
    loadMedicines();
}

// ==========================================
// CUSTOMER SHOPPING CART LOGIC
// ==========================================

async function syncCart() {
    const user = getUser();
    if (!user || user.role !== "customer") return;

    try {
        const cart = await apiFetch("cart");
        if (cart) {
            renderCartDrawer(cart);
            updateCartBadge(cart.items.reduce((acc, item) => acc + item.quantity, 0));
        }
    } catch (err) {
        console.error("Error fetching cart:", err);
    }
}

function updateCartBadge(count) {
    const badge = document.getElementById("cart-badge");
    if (!badge) return;
    badge.innerText = count;
    badge.style.display = count > 0 ? "flex" : "none";
}

function toggleCartDrawer() {
    const drawer = document.getElementById("cart-drawer");
    if (!drawer) return;
    drawer.classList.toggle("open");
}

function renderCartDrawer(cart) {
    const list = document.getElementById("cart-items-list");
    const summaryTotal = document.getElementById("cart-summary-total");
    const checkoutBtn = document.getElementById("cart-checkout-btn");

    if (!list) return;

    if (cart.items.length === 0) {
        list.innerHTML = `
            <div class="text-center py-16 text-slate-400">
                <i class="fas fa-shopping-basket text-4xl mb-4"></i>
                <p>Your shopping cart is empty.</p>
            </div>
        `;
        if (summaryTotal) summaryTotal.innerText = "₹0.00";
        if (checkoutBtn) checkoutBtn.disabled = true;
        return;
    }

    list.innerHTML = "";
    cart.items.forEach(item => {
        const fallbackImg = "https://images.unsplash.com/photo-1584308666744-24d5c474f2ae?q=80&w=300&auto=format&fit=crop";
        let imgUrl = item.image || fallbackImg;
        if (imgUrl.startsWith("/media/")) {
            imgUrl = `http://localhost:8000${imgUrl}`;
        }

        const div = document.createElement("div");
        div.className = "flex items-center gap-4 py-4 border-b border-slate-100";
        div.innerHTML = `
            <img src="${imgUrl}" alt="${item.medicineName}" class="w-12 h-12 object-cover rounded-md" onerror="this.src='${fallbackImg}'">
            <div class="flex-grow">
                <h4 class="font-bold text-slate-800 text-sm mb-1">${item.medicineName}</h4>
                <div class="flex justify-between items-center">
                    <span class="text-teal-600 font-semibold text-xs">₹${item.price}</span>
                    <div class="flex items-center gap-2">
                        <button onclick="updateCartItemQty('${item.medicineId}', ${item.quantity - 1})" class="w-6 h-6 rounded-full border border-slate-200 flex justify-center items-center text-xs hover:bg-slate-50">-</button>
                        <span class="text-sm font-semibold text-slate-700 w-4 text-center">${item.quantity}</span>
                        <button onclick="updateCartItemQty('${item.medicineId}', ${item.quantity + 1})" class="w-6 h-6 rounded-full border border-slate-200 flex justify-center items-center text-xs hover:bg-slate-50">+</button>
                    </div>
                </div>
            </div>
            <button onclick="removeCartItem('${item.medicineId}')" class="text-rose-500 hover:text-rose-600 p-2"><i class="fas fa-trash-alt"></i></button>
        `;
        list.appendChild(div);
    });

    if (summaryTotal) summaryTotal.innerText = `₹${cart.total.toFixed(2)}`;
    if (checkoutBtn) checkoutBtn.disabled = false;
}

// Add Item View controller
async function addToCart(medicineId, quantity = 1) {
    const user = getUser();
    if (!user) {
        showToast("Please login as a customer to buy medicines.", "error");
        setTimeout(() => {
            window.location.href = "login.html";
        }, 1200);
        return;
    }

    if (user.role === "admin") {
        showToast("Admins cannot purchase medicines.", "error");
        return;
    }

    try {
        const res = await apiFetch("cart/add", {
            method: "POST",
            body: JSON.stringify({ medicineId, quantity })
        });
        if (res) {
            showToast("Added to cart!", "success");
            await syncCart();
        }
    } catch (err) {
        console.error("Error adding to cart:", err);
    }
}

// Update Qty
async function updateCartItemQty(medicineId, quantity) {
    try {
        const res = await apiFetch("cart/update", {
            method: "PUT",
            body: JSON.stringify({ medicineId, quantity })
        });
        if (res) {
            await syncCart();
        }
    } catch (err) {
        console.error("Error updating cart:", err);
    }
}

// Remove Item
async function removeCartItem(medicineId) {
    try {
        const res = await apiFetch(`cart/remove/${medicineId}`, {
            method: "DELETE"
        });
        if (res) {
            showToast("Item removed.", "success");
            await syncCart();
        }
    } catch (err) {
        console.error("Error removing from cart:", err);
    }
}

// Checkout Modal Open/Close
function toggleCheckoutModal(open = true) {
    const modal = document.getElementById("checkout-modal");
    if (!modal) return;
    
    if (open) {
        const user = getUser();
        if (user) {
            document.getElementById("checkout-address").value = user.address || "";
        }
        modal.classList.add("open");
    } else {
        modal.classList.remove("open");
    }
}

// Place Order
async function placeCustomerOrder(e) {
    e.preventDefault();
    const address = document.getElementById("checkout-address").value;
    const paymentMethod = document.getElementById("checkout-payment").value;

    if (!address) {
        showToast("Shipping address is required.", "error");
        return;
    }

    try {
        const res = await apiFetch("orders", {
            method: "POST",
            body: JSON.stringify({ address, paymentMethod })
        });
        if (res) {
            showToast("Order placed successfully!", "success");
            toggleCheckoutModal(false);
            toggleCartDrawer();
            await syncCart();
            // Redirect to profile page after 1.5 seconds to see orders
            setTimeout(() => {
                window.location.href = "profile.html";
            }, 1500);
        }
    } catch (err) {
        console.error("Error placing order:", err);
    }
}

// Auto-refresh clients list
let refreshInterval = null;
let isHoveringClients = false;
let lastRefreshTime = 0;
const REFRESH_COOLDOWN = 5000; // 5 seconds
let allClients = [];
let clientsExpanded = false;

function toggleAddForm() {
    const form = document.getElementById('add-client-form');
    const btn = document.getElementById('toggle-form-btn');
    if (form.classList.contains('hidden')) {
        form.classList.remove('hidden');
        btn.classList.add('hidden');
    } else {
        form.classList.add('hidden');
        btn.classList.remove('hidden');
    }
}

async function loadClients() {
    try {
        const response = await fetch('/api/clients');
        if (!response.ok) return;
        
        allClients = await response.json();
        const tbody = document.getElementById('clients-tbody');
        const moreContainer = document.getElementById('clients-more-container');
        const moreBtn = document.getElementById('clients-more-btn');
        
        // Sắp xếp: online lên đầu
        allClients.sort((a, b) => {
            if (a.connection === 'online' && b.connection !== 'online') return -1;
            if (a.connection !== 'online' && b.connection === 'online') return 1;
            if (a.connection === 'offline' && b.connection === 'unknown') return -1;
            if (a.connection === 'unknown' && b.connection === 'offline') return 1;
            return 0;
        });
        
        if (allClients.length === 0) {
            tbody.innerHTML = "<tr><td colspan='7'><i>No clients registered yet. Clients will be auto-detected when they connect.</i></td></tr>";
            moreContainer.classList.add('hidden');
            return;
        }

        // Hiển thị 8 dòng đầu, hoặc tất cả nếu đã expand
        const displayClients = clientsExpanded ? allClients : allClients.slice(0, 8);

        let html = '';
        displayClients.forEach(client => {
            // Status badge
            let statusClass, statusText;
            if (client.status === 'active') {
                statusClass = 'status-active';
                statusText = '✅ Active';
            } else if (client.status === 'pending') {
                statusClass = 'status-pending';
                statusText = '⏳ Pending';
            } else {
                statusClass = 'status-inactive';
                statusText = '⏸️ Inactive';
            }
            
            let connClass = 'conn-unknown';
            if (client.connection === 'online') connClass = 'conn-online';
            else if (client.connection === 'offline') connClass = 'conn-offline';
            
            // Action buttons based on status
            let actionButtons = '';
            if (client.status === 'pending') {
                // Pending: Show Approve and Reject buttons
                actionButtons = `
                    <button onclick="approveClient('${escapeHtml(client.ip)}')" 
                            class="btn btn-small btn-primary">
                        ✅ Approve
                    </button>
                    <button onclick="rejectClient('${escapeHtml(client.ip)}')" 
                            class="btn btn-small btn-danger">
                        ❌ Reject
                    </button>
                `;
            } else {
                // Active/Inactive: Show toggle and delete
                const toggleText = client.status === 'active' ? '⏸️ Deactivate' : '▶️ Activate';
                const toggleAction = client.status === 'active' ? 'deactivate' : 'activate';
                actionButtons = `
                    <button onclick="toggleClient('${escapeHtml(client.ip)}', '${toggleAction}')" 
                            class="btn btn-small ${client.status === 'active' ? 'btn-warning' : 'btn-primary'}">
                        ${toggleText}
                    </button>
                    <button onclick="deleteClient('${escapeHtml(client.ip)}')" 
                            class="btn btn-small btn-danger">
                        🗑️ Delete
                    </button>
                `;
            }
            
            html += `
                <tr>
                    <td><strong>${escapeHtml(client.name || client.ip)}</strong></td>
                    <td>${escapeHtml(client.ip)}</td>
                    <td><span class="status-badge ${statusClass}">${statusText}</span></td>
                    <td><span class="connection-badge ${connClass}">${escapeHtml(client.connection)}</span></td>
                    <td>${escapeHtml(client.last_seen || 'never')}</td>
                    <td>${escapeHtml(client.created_at || '')}</td>
                    <td>
                        <div class="action-buttons">
                            ${actionButtons}
                        </div>
                    </td>
                </tr>
            `;
        });
        tbody.innerHTML = html;
        
        // Hiển thị nút "more" nếu có hơn 8 clients
        if (allClients.length > 8) {
            moreContainer.classList.remove('hidden');
            moreBtn.textContent = clientsExpanded ? 'Show Less' : 'Show More';
        } else {
            moreContainer.classList.add('hidden');
        }
    } catch (error) {
        console.error('Error loading clients:', error);
    }
}

function toggleClientsMore() {
    clientsExpanded = !clientsExpanded;
    loadClients();
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function approveClient(ip) {
    if (!confirm(`Approve client ${ip}? This will allow them to sync files.`)) return;
    
    try {
        const response = await fetch(`/clients/approve`, {
            method: 'POST',
            headers: {'Content-Type': 'application/x-www-form-urlencoded'},
            body: `ip_address=${encodeURIComponent(ip)}`
        });
        
        if (response.ok) {
            loadClients();
        } else {
            alert('Failed to approve client');
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Error approving client');
    }
}

async function rejectClient(ip) {
    if (!confirm(`Reject client ${ip}? This will remove them from the system.`)) return;
    
    try {
        const response = await fetch(`/clients/reject`, {
            method: 'POST',
            headers: {'Content-Type': 'application/x-www-form-urlencoded'},
            body: `ip_address=${encodeURIComponent(ip)}`
        });
        
        if (response.ok) {
            loadClients();
        } else {
            alert('Failed to reject client');
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Error rejecting client');
    }
}

async function toggleClient(ip, action) {
    if (!confirm(`Are you sure you want to ${action} client ${ip}?`)) return;
    
    try {
        const response = await fetch(`/clients/${action}`, {
            method: 'POST',
            headers: {'Content-Type': 'application/x-www-form-urlencoded'},
            body: `ip_address=${encodeURIComponent(ip)}`
        });
        
        if (response.ok) {
            loadClients();
        } else {
            alert('Failed to update client status');
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Error updating client status');
    }
}

async function deleteClient(ip) {
    if (!confirm(`Are you sure you want to delete client ${ip}? This action cannot be undone.`)) return;
    
    try {
        const response = await fetch(`/clients/delete`, {
            method: 'POST',
            headers: {'Content-Type': 'application/x-www-form-urlencoded'},
            body: `ip_address=${encodeURIComponent(ip)}`
        });
        
        if (response.ok) {
            loadClients();
        } else {
            alert('Failed to delete client');
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Error deleting client');
    }
}

// Handle add client form
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('add-client-form');
    if (form) {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const formData = new FormData(e.target);
            const params = new URLSearchParams(formData);
            
            try {
                const response = await fetch('/clients/add', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                    body: params.toString()
                });
                
                const messageDiv = document.getElementById('add-message');
                messageDiv.classList.remove('hidden');
                
                if (response.ok) {
                    messageDiv.classList.add('success-message');
                    messageDiv.classList.remove('error-message');
                    messageDiv.textContent = '✅ Client added successfully!';
                    e.target.reset();
                    loadClients();
                } else {
                    messageDiv.classList.add('error-message');
                    messageDiv.classList.remove('success-message');
                    messageDiv.textContent = '❌ Failed to add client. IP may already exist.';
                }
                
                setTimeout(() => {
                    messageDiv.classList.add('hidden');
                }, 3000);
            } catch (error) {
                console.error('Error:', error);
                const messageDiv = document.getElementById('add-message');
                messageDiv.classList.remove('hidden');
                messageDiv.classList.add('error-message');
                messageDiv.classList.remove('success-message');
                messageDiv.textContent = '❌ Error adding client';
            }
        });
    }
});

// Function to refresh clients (only if not hovering)
function refreshClients() {
    const now = Date.now();
    // Chỉ refresh nếu đã qua cooldown period và không đang hover
    if (now - lastRefreshTime < REFRESH_COOLDOWN || isHoveringClients) {
        return;
    }
    loadClients();
    lastRefreshTime = now;
}

// Pause refresh when hovering over clients table
const clientsSection = document.querySelector('#clients-tbody')?.closest('section');
if (clientsSection) {
    clientsSection.addEventListener('mouseenter', () => {
        isHoveringClients = true;
    });
    clientsSection.addEventListener('mouseleave', () => {
        isHoveringClients = false;
        // Refresh ngay khi rời chuột (nếu đã qua cooldown)
        const now = Date.now();
        if (now - lastRefreshTime >= REFRESH_COOLDOWN) {
            loadClients();
            lastRefreshTime = now;
        }
    });
}

// Stop auto-refresh when page is hidden/inactive
document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
        if (refreshInterval) {
            clearInterval(refreshInterval);
            refreshInterval = null;
        }
    } else {
        if (!refreshInterval) {
            // Initial load
            loadClients();
            // Set interval for periodic updates
            refreshInterval = setInterval(refreshClients, REFRESH_COOLDOWN);
        }
    }
});

// Initial load and auto-refresh
loadClients();
refreshInterval = setInterval(refreshClients, REFRESH_COOLDOWN);

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (refreshInterval) clearInterval(refreshInterval);
});


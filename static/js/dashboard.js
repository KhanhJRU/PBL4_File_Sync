// Auto-refresh dashboard data without page reload
let refreshInterval = null;

let allClients = [];
let clientsExpanded = false;

async function updateClients() {
    try {
        const response = await fetch('/api/clients');
        if (!response.ok) return;
        
        allClients = await response.json();
        const tbody = document.getElementById('clients-tbody');
        const moreContainer = document.getElementById('clients-more-container');
        const moreBtn = document.getElementById('clients-more-btn');
        
        if (allClients.length === 0) {
            tbody.innerHTML = "<tr><td colspan='4'><i>No clients configured. Clients will be auto-detected when they connect.</i></td></tr>";
            moreContainer.classList.add('hidden');
            return;
        }

        // Hiển thị 8 dòng đầu, hoặc tất cả nếu đã expand
        const displayClients = clientsExpanded ? allClients : allClients.slice(0, 8);
        
        let html = '';
        displayClients.forEach(client => {
            // Connection color: online/offline từ probe
            let connColor = '#4caf50';
            if (client.connection === 'offline') connColor = '#f44336';
            else if (client.connection === 'unknown') connColor = '#9e9e9e';
            
            html += `
                <tr>
                    <td><strong>${escapeHtml(client.name || client.ip)}</strong></td>
                    <td>${escapeHtml(client.ip)}</td>
                    <td style='color:${connColor};font-weight:bold'>${escapeHtml(client.connection)}</td>
                    <td>${escapeHtml(client.last_seen || 'never')}</td>
                </tr>
            `;
        });
        
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
        tbody.innerHTML = html;
        
        // Hiển thị nút "more" nếu có hơn 8 clients
        if (allClients.length > 8) {
            moreContainer.classList.remove('hidden');
            moreBtn.textContent = clientsExpanded ? 'Show Less' : 'Show More';
        } else {
            moreContainer.classList.add('hidden');
        }
    } catch (error) {
        console.error('Error updating clients:', error);
    }
}

function toggleClientsMore() {
    clientsExpanded = !clientsExpanded;
    updateClients();
}

let allFiles = [];
let filesExpanded = false;

async function updateFiles() {
    try {
        const response = await fetch('/api/files');
        if (!response.ok) return;
        
        allFiles = await response.json();
        const tbody = document.getElementById('files-tbody');
        const moreContainer = document.getElementById('files-more-container');
        const moreBtn = document.getElementById('files-more-btn');
        
        if (allFiles.length === 0) {
            tbody.innerHTML = "<tr><td colspan='4'><i>No files in STORAGE directory.</i></td></tr>";
            moreContainer.classList.add('hidden');
            return;
        }

        // Hiển thị 8 dòng đầu, hoặc tất cả nếu đã expand
        const displayFiles = filesExpanded ? allFiles : allFiles.slice(0, 8);
        
        let html = '';
        displayFiles.forEach(file => {
            const encodedName = encodeURIComponent(file.name);
            html += `
                <tr>
                    <td>${file.name}</td>
                    <td>${file.size}</td>
                    <td>${file.mtime}</td>
                    <td>
                        <a href='/view?file=${encodedName}'>View</a> | 
                        <a href='/download?file=${encodedName}'>Download</a>
                    </td>
                </tr>
            `;
        });
        tbody.innerHTML = html;
        
        // Hiển thị nút "more" nếu có hơn 8 files
        if (allFiles.length > 8) {
            moreContainer.classList.remove('hidden');
            moreBtn.textContent = filesExpanded ? 'Show Less' : 'Show More';
        } else {
            moreContainer.classList.add('hidden');
        }
    } catch (error) {
        console.error('Error updating files:', error);
    }
}

function toggleFilesMore() {
    filesExpanded = !filesExpanded;
    updateFiles();
}

let isHoveringFiles = false;
let isHoveringClients = false;
let lastRefreshTime = 0;
const REFRESH_COOLDOWN = 5000; // 5 seconds

async function refreshDashboard() {
    const now = Date.now();
    // Chỉ refresh nếu đã qua cooldown period
    if (now - lastRefreshTime < REFRESH_COOLDOWN) {
        return;
    }
    
    // Chỉ refresh clients nếu không đang hover vào clients section
    if (!isHoveringClients) {
        await updateClients();
    }
    // Chỉ refresh files nếu không đang hover vào files section
    if (!isHoveringFiles) {
        await updateFiles();
    }
    
    lastRefreshTime = now;
}

// Start auto-refresh every 5 seconds
function startAutoRefresh() {
    // Initial update
    refreshDashboard();
    
    // Set interval for periodic updates
    refreshInterval = setInterval(() => {
        // Chỉ refresh nếu không có section nào đang được hover
        if (!isHoveringFiles && !isHoveringClients) {
            refreshDashboard();
        }
    }, REFRESH_COOLDOWN);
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
            startAutoRefresh();
        }
    }
});

// Pause refresh when hovering over files section
const filesSection = document.querySelector('#files-tbody')?.closest('section');
if (filesSection) {
    filesSection.addEventListener('mouseenter', () => {
        isHoveringFiles = true;
    });
    filesSection.addEventListener('mouseleave', () => {
        isHoveringFiles = false;
    });
}

// Pause refresh when hovering over clients section
const clientsSection = document.querySelector('#clients-tbody')?.closest('section');
if (clientsSection) {
    clientsSection.addEventListener('mouseenter', () => {
        isHoveringClients = true;
    });
    clientsSection.addEventListener('mouseleave', () => {
        isHoveringClients = false;
    });
}

// Start when page loads
window.addEventListener('load', startAutoRefresh);


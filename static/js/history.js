let statsChart = null;
let chartLoaded = false;
let allStats = [];
let statsExpanded = false;
let allHistory = [];
let historyExpanded = false;

// Auto-refresh variables
let refreshInterval = null;
let isHoveringHistory = false;
let isHoveringStats = false;
let lastRefreshTime = 0;
const REFRESH_COOLDOWN = 10000; // 10 seconds (tăng từ 5s để giảm tần suất refresh)

// Parse initial data from server
window.addEventListener('DOMContentLoaded', () => {
    const statsRows = document.querySelectorAll('#stats_rows tr');
    allStats = Array.from(statsRows).map(row => ({
        ip: row.cells[0]?.textContent || '',
        modified: row.cells[1]?.textContent || '0',
        deleted: row.cells[2]?.textContent || '0',
        other: row.cells[3]?.textContent || '0',
        html: row.outerHTML
    }));
    
    const historyRows = document.querySelectorAll('#history_rows tr');
    allHistory = Array.from(historyRows).map(row => ({
        html: row.outerHTML
    }));
    
    // Apply pagination on load
    applyStatsPagination();
    applyHistoryPagination();
    
    // Setup hover detection
    setupHoverDetection();
    
    // Start auto-refresh
    startAutoRefresh();
});

function setupHoverDetection() {
    // Pause refresh when hovering over history section
    const historySection = document.querySelector('#history_rows')?.closest('section');
    if (historySection) {
        historySection.addEventListener('mouseenter', () => {
            isHoveringHistory = true;
        });
        historySection.addEventListener('mouseleave', () => {
            isHoveringHistory = false;
            // Refresh ngay khi mouse leave nếu đã qua cooldown
            const now = Date.now();
            if (now - lastRefreshTime >= REFRESH_COOLDOWN) {
                refreshHistory();
            }
        });
    }

    // Pause refresh when hovering over stats section
    const statsSection = document.querySelector('#stats_rows')?.closest('section');
    if (statsSection) {
        statsSection.addEventListener('mouseenter', () => {
            isHoveringStats = true;
        });
        statsSection.addEventListener('mouseleave', () => {
            isHoveringStats = false;
            // Refresh ngay khi mouse leave nếu đã qua cooldown
            const now = Date.now();
            if (now - lastRefreshTime >= REFRESH_COOLDOWN) {
                refreshHistory();
            }
        });
    }
}

function applyStatsPagination() {
    const tbody = document.getElementById('stats_rows');
    const moreContainer = document.getElementById('stats-more-container');
    const moreBtn = document.getElementById('stats-more-btn');
    
    if (allStats.length === 0) {
        moreContainer.classList.add('hidden');
        return;
    }
    
    const displayStats = statsExpanded ? allStats : allStats.slice(0, 8);
    tbody.innerHTML = displayStats.map(s => s.html).join('');
    
    if (allStats.length > 8) {
        moreContainer.classList.remove('hidden');
        moreBtn.textContent = statsExpanded ? 'Show Less' : 'Show More';
    } else {
        moreContainer.classList.add('hidden');
    }
}

function applyHistoryPagination() {
    const tbody = document.getElementById('history_rows');
    const moreContainer = document.getElementById('history-more-container');
    const moreBtn = document.getElementById('history-more-btn');
    
    if (allHistory.length === 0) {
        moreContainer.classList.add('hidden');
        return;
    }
    
    const displayHistory = historyExpanded ? allHistory : allHistory.slice(0, 8);
    tbody.innerHTML = displayHistory.map(h => h.html).join('');
    
    if (allHistory.length > 8) {
        moreContainer.classList.remove('hidden');
        moreBtn.textContent = historyExpanded ? 'Show Less' : 'Show More';
    } else {
        moreContainer.classList.add('hidden');
    }
}

function toggleStatsMore() {
    statsExpanded = !statsExpanded;
    applyStatsPagination();
}

function toggleHistoryMore() {
    historyExpanded = !historyExpanded;
    applyHistoryPagination();
}

async function toggleChart() {
    const container = document.getElementById('chartContainer');
    const btn = document.getElementById('toggleChartBtn');
    
    if (container.classList.contains('hidden')) {
        // Hiển thị biểu đồ
        container.classList.remove('hidden');
        btn.textContent = '📊 Hide Chart';
        
        // Chỉ load và tạo biểu đồ lần đầu
        if (!chartLoaded) {
            await loadAndRenderChart();
            chartLoaded = true;
        }
    } else {
        // Ẩn biểu đồ
        container.classList.add('hidden');
        btn.textContent = '📊 Show Chart';
    }
}

async function loadAndRenderChart() {
    try {
        // Lấy dữ liệu từ API
        const response = await fetch('/api/stats');
        if (!response.ok) {
            console.error('Failed to fetch stats');
            return;
        }
        
        const statsData = await response.json();
        
        if (statsData.length === 0) {
            document.getElementById('chartContainer').innerHTML = '<p style="text-align: center; color: #999;">No statistics data available.</p>';
            return;
        }
        
        // Chuẩn bị dữ liệu cho Chart.js
        const labels = statsData.map(row => row.client_ip || 'Unknown');
        const modifiedData = statsData.map(row => row.modified);
        const deletedData = statsData.map(row => row.deleted);
        const otherData = statsData.map(row => row.other);
        
        // Tạo biểu đồ
        const ctx = document.getElementById('statsChart').getContext('2d');
        statsChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Modified',
                        data: modifiedData,
                        backgroundColor: 'rgba(76, 175, 80, 0.8)',
                        borderColor: 'rgba(76, 175, 80, 1)',
                        borderWidth: 1
                    },
                    {
                        label: 'Deleted',
                        data: deletedData,
                        backgroundColor: 'rgba(244, 67, 54, 0.8)',
                        borderColor: 'rgba(244, 67, 54, 1)',
                        borderWidth: 1
                    },
                    {
                        label: 'Other',
                        data: otherData,
                        backgroundColor: 'rgba(255, 152, 0, 0.8)',
                        borderColor: 'rgba(255, 152, 0, 1)',
                        borderWidth: 1
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                    x: {
                        stacked: true,
                        ticks: {
                            color: '#e0e0e0'
                        },
                        grid: {
                            color: 'rgba(255, 255, 255, 0.1)'
                        }
                    },
                    y: {
                        stacked: true,
                        beginAtZero: true,
                        ticks: {
                            color: '#e0e0e0',
                            stepSize: 1
                        },
                        grid: {
                            color: 'rgba(255, 255, 255, 0.1)'
                        }
                    }
                },
                plugins: {
                    legend: {
                        labels: {
                            color: '#e0e0e0'
                        }
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false
                    }
                }
            }
        });
    } catch (error) {
        console.error('Error loading chart:', error);
        document.getElementById('chartContainer').innerHTML = '<p style="text-align: center; color: #f44336;">Error loading chart data.</p>';
    }
}

// Auto-refresh functions
async function updateHistory() {
    try {
        const response = await fetch('/api/history');
        if (!response.ok) {
            console.error('[History] API response not OK:', response.status);
            return;
        }
        
        const historyData = await response.json();
        const tbody = document.getElementById('history_rows');
        const moreContainer = document.getElementById('history-more-container');
        const moreBtn = document.getElementById('history-more-btn');
        
        if (!tbody) {
            console.error('[History] history_rows element not found');
            return;
        }
        
        if (historyData.length === 0) {
            tbody.innerHTML = "<tr><td colspan='5'><i>No history records.</i></td></tr>";
            moreContainer.classList.add('hidden');
            return;
        }
        
        // Convert to HTML rows
        allHistory = historyData.map(rec => {
            const html = `
                <tr>
                    <td>${escapeHtml(rec.time)}</td>
                    <td>${escapeHtml(rec.client_ip)}</td>
                    <td>${escapeHtml(rec.event)}</td>
                    <td>${escapeHtml(rec.file)}</td>
                    <td>${escapeHtml(rec.size)}</td>
                </tr>
            `;
            return { html };
        });
        
        applyHistoryPagination();
        console.log('[History] Updated', historyData.length, 'records');
    } catch (error) {
        console.error('[History] Error updating history:', error);
    }
}

async function updateStats() {
    try {
        const response = await fetch('/api/stats');
        if (!response.ok) {
            console.error('[Stats] API response not OK:', response.status);
            return;
        }
        
        const statsData = await response.json();
        const tbody = document.getElementById('stats_rows');
        const moreContainer = document.getElementById('stats-more-container');
        const moreBtn = document.getElementById('stats-more-btn');
        
        if (!tbody) {
            console.error('[Stats] stats_rows element not found');
            return;
        }
        
        if (statsData.length === 0) {
            tbody.innerHTML = "<tr><td colspan='4'><i>No statistics data.</i></td></tr>";
            moreContainer.classList.add('hidden');
            return;
        }
        
        // Convert to HTML rows
        allStats = statsData.map(row => {
            const html = `
                <tr>
                    <td>${escapeHtml(row.client_ip)}</td>
                    <td>${escapeHtml(String(row.modified))}</td>
                    <td>${escapeHtml(String(row.deleted))}</td>
                    <td>${escapeHtml(String(row.other))}</td>
                </tr>
            `;
            return {
                ip: row.client_ip,
                modified: String(row.modified),
                deleted: String(row.deleted),
                other: String(row.other),
                html
            };
        });
        
        applyStatsPagination();
        console.log('[Stats] Updated', statsData.length, 'clients');
    } catch (error) {
        console.error('[Stats] Error updating stats:', error);
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

async function refreshHistory() {
    const now = Date.now();
    // Chỉ refresh nếu đã qua cooldown period (hoặc là lần đầu - lastRefreshTime = 0)
    if (lastRefreshTime > 0 && now - lastRefreshTime < REFRESH_COOLDOWN) {
        return;
    }
    
    try {
        // Chỉ refresh stats nếu không đang hover vào stats section
        if (!isHoveringStats) {
            await updateStats();
        }
        // Chỉ refresh history nếu không đang hover vào history section
        if (!isHoveringHistory) {
            await updateHistory();
        }
        
        lastRefreshTime = now;
    } catch (error) {
        console.error('[History] Error refreshing:', error);
    }
}

// Start auto-refresh every 5 seconds
function startAutoRefresh() {
    // Reset lastRefreshTime để initial update chạy ngay
    lastRefreshTime = 0;
    
    // Initial update
    refreshHistory();
    
    // Set interval for periodic updates
    refreshInterval = setInterval(() => {
        // Chỉ refresh nếu không có section nào đang được hover
        if (!isHoveringHistory && !isHoveringStats) {
            refreshHistory();
        }
    }, REFRESH_COOLDOWN);
    
    console.log('[History] Auto-refresh started');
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



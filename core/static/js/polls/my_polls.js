document.addEventListener('DOMContentLoaded', function() {
    console.log('%cMy Polls Dashboard - Rayger Loaded', 'color: #60a5fa; font-weight: bold');

    const ctx = document.getElementById('myPollsChart');
    const dataScript = document.getElementById('my-polls-chart-data');
    if (!ctx || !dataScript) return;

    const chartData = JSON.parse(dataScript.textContent);

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: chartData.map(item => item.label),
            datasets: [{
                label: 'Votes',
                data: chartData.map(item => item.votes),
                backgroundColor: '#3b82f6',
                borderRadius: 6,
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.raw + ' votes';
                        }
                    }
                }
            },
            scales: {
                x: {
                    ticks: { color: '#94a3b8' },
                    grid: { color: '#334155' }
                },
                y: {
                    beginAtZero: true,
                    ticks: { color: '#94a3b8', precision: 0 },
                    grid: { color: '#334155' }
                }
            }
        }
    });
});
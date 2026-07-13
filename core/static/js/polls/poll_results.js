document.addEventListener('DOMContentLoaded', function() {
    console.log('%cPoll Results Page - Rayger Loaded', 'color: #60a5fa; font-weight: bold');

    const ctx = document.getElementById('pollPieChart');
    const dataScript = document.getElementById('chart-data');
    if (!ctx || !dataScript) return;

    const chartData = JSON.parse(dataScript.textContent);

    const labels = chartData.map(item => item.label);
    const data = chartData.map(item => item.percentage);

    const colors = [
        '#3b82f6', '#f97316', '#22c55e', '#e11d48',
        '#a855f7', '#eab308', '#06b6d4', '#ec4899'
    ];

    new Chart(ctx, {
        type: 'pie',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors.slice(0, labels.length),
                borderColor: '#0f172a',
                borderWidth: 3
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#e2e8f0', padding: 15, font: { size: 14 } }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.label + ': ' + context.raw.toFixed(1) + '%';
                        }
                    }
                }
            },
            animation: {
                duration: 1800,
                easing: 'easeOutQuart'
            }
        }
    });
});
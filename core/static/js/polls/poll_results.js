document.addEventListener('DOMContentLoaded', function() {
    console.log('%cPoll Results Page - Rayger Loaded', 'color: #60a5fa; font-weight: bold');

    const ctx = document.getElementById('pollPieChart');
    const dataScript = document.getElementById('chart-data');
    if (!ctx || !dataScript) return;

    let chartData = JSON.parse(dataScript.textContent);

    const colors = [
        '#3b82f6', '#f97316', '#22c55e', '#e11d48',
        '#a855f7', '#eab308', '#06b6d4', '#ec4899'
    ];

    const chart = new Chart(ctx, {
        type: 'pie',
        data: {
            labels: chartData.map(item => item.label),
            datasets: [{
                data: chartData.map(item => item.percentage),
                backgroundColor: colors.slice(0, chartData.length),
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
                duration: 800,
                easing: 'easeOutQuart'
            }
        }
    });

    // Live update via WebSocket
    const pollId = window.location.pathname.split('/')[1];
    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
    const socket = new WebSocket(`${protocol}://${window.location.host}/ws/poll/${pollId}/`);

    socket.onmessage = function(event) {
        const data = JSON.parse(event.data);

        // Update total votes text
        const totalVotesEl = document.querySelector('.total-votes strong');
        if (totalVotesEl) {
            totalVotesEl.textContent = data.total_votes;
        }

        // Update progress bars and percentages
        data.options.forEach(function(option) {
            const items = document.querySelectorAll('.result-item');
            items.forEach(function(item) {
                const textEl = item.querySelector('.option-text');
                if (textEl && textEl.textContent.trim() === option.label) {
                    const percentEl = item.querySelector('.percentage');
                    const barEl = item.querySelector('.progress-bar');
                    const votesEl = item.querySelector('.votes');

                    if (percentEl) percentEl.textContent = option.percentage + '%';
                    if (barEl) barEl.style.width = option.percentage + '%';
                    if (votesEl) votesEl.textContent = option.votes + ' votes';
                }
            });
        });

        // Update chart
        chart.data.labels = data.options.map(o => o.label);
        chart.data.datasets[0].data = data.options.map(o => o.percentage);
        chart.update();
    };

    socket.onclose = function() {
        console.log('WebSocket closed');
    };
});
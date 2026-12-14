// Leader dashboard: stat cards + two bar charts (who works the most)
const COLORS = ['#f4d35a','#e08848','#5db6f6','#ffd9b8','#ff8fab','#fcd97d','#7fd0cf','#d9776d','#6aa5c2','#69c48f'];

// Draws each bar's value above it, like the reference design
const valueLabels = {
  id: 'valueLabels',
  afterDatasetsDraw(chart) {
    const {ctx} = chart;
    ctx.save(); ctx.fillStyle = '#555'; ctx.font = '12px Segoe UI, Arial'; ctx.textAlign = 'center';
    chart.getDatasetMeta(0).data.forEach((bar, i) => ctx.fillText(chart.data.datasets[0].data[i], bar.x, bar.y - 6));
    ctx.restore();
  }
};

function makeChart(id, labels, data, name) {
  new Chart(document.getElementById(id), {
    type: 'bar',
    data: {labels, datasets: [{label: name, data, backgroundColor: labels.map((_, i) => COLORS[i % COLORS.length])}]},
    options: {maintainAspectRatio: false, plugins: {legend: {display: false}},
              scales: {y: {beginAtZero: true, grid: {color: '#eceff4'}}, x: {grid: {color: '#eceff4'}}}},
    plugins: [valueLabels]
  });
}

fetch('/api/leader/stats').then(r => r.json()).then(d => {
  document.getElementById('s-members').textContent = d.total_members;
  document.getElementById('s-present').textContent = d.present_today;
  document.getElementById('s-tasks').textContent = d.total_tasks;
  document.getElementById('s-done').textContent = d.done_tasks;
  makeChart('chartTasks', d.names, d.tasks_done, 'Parts done');
  makeChart('chartHours', d.names, d.hours, 'Hours');
});

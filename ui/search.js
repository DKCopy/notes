'use strict';
const form = document.querySelector('#filters');
const query = document.querySelector('#query');
const topic = document.querySelector('#topic');
const year = document.querySelector('#year');
const result = document.querySelector('#result');
const entries = [...document.querySelectorAll('.entries li')].map(item => ({
  item,
  text: (item.textContent + ' ' + item.dataset.id).normalize('NFKC').toLowerCase(),
}));
const initial = new URLSearchParams(location.search).get('topic');
if (initial && [...topic.options].some(option => option.value === initial)) topic.value = initial;
function filter() {
  document.querySelectorAll('[data-filter-topic]').forEach(a =>
    a.classList.toggle('active', a.dataset.filterTopic === topic.value));
  const words = query.value.normalize('NFKC').trim().toLowerCase().split(/\s+/).filter(Boolean);
  let count = 0;
  for (const {item, text} of entries) {
    item.hidden = !((!topic.value || item.dataset.topic === topic.value) &&
      (!year.value || item.dataset.year === year.value) && words.every(word => text.includes(word)));
    if (!item.hidden) count++;
  }
  result.textContent = count ? `${count} 篇 · 按发布时间倒序` : '没有匹配的文章，试试其他条件。';
}
form.addEventListener('submit', event => event.preventDefault());
form.addEventListener('input', filter);
form.addEventListener('change', filter);
form.addEventListener('reset', () => requestAnimationFrame(filter));
document.querySelectorAll('[data-filter-topic]').forEach(link => link.addEventListener('click', event => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  form.reset();
  topic.value = link.dataset.filterTopic;
  const url = new URL(location.href);
  url.searchParams.delete('topic');
  url.hash = 'archive';
  history.replaceState(null, '', url);
  filter();
  document.querySelector('#archive').scrollIntoView();
  query.focus({preventScroll: true});
}));
form.hidden = false;
filter();

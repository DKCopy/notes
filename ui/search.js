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
function filter() {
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
form.hidden = false;
filter();

// Offers the arcade's items by name where a grown-up types the one to give.
// The lobby keeps the list, at /avatar/items.json, on the same address as this page.
// Conduit keeps none, so without the list an id can still be typed by hand.

// The admin page loads this before the form is on the page, so it waits for the form.
document.addEventListener('DOMContentLoaded', () => {
  const field = document.getElementById('id_item');
  if (!field) return;

  fetch('/avatar/items.json')
    .then((response) => response.json())
    .then(({ items }) => {
      const offered = document.createElement('datalist');
      offered.id = field.getAttribute('list');
      for (const item of items) {
        // A free item is everyone's already.
        if (item.cost === 0) continue;
        const option = document.createElement('option');
        option.value = item.id;
        option.label = item.name;
        offered.append(option);
      }
      field.after(offered);
    })
    .catch(() => {});
});

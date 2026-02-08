const container = document.getElementById("newsContainer");
const template = document.getElementById("cardTemplate");
const categoryFilter = document.getElementById("categoryFilter");
const searchInput = document.getElementById("searchInput");
const lastUpdated = document.getElementById("lastUpdated");
const refreshButton = document.getElementById("refreshButton");
const feedStatus = document.getElementById("feedStatus");

let allItems = [];

const formatDate = (value) => {
  if (!value) return "";
  const date = new Date(value);
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
};

const renderItems = () => {
  const query = searchInput.value.trim().toLowerCase();
  const category = categoryFilter.value;

  container.innerHTML = "";

  const filtered = allItems.filter((item) => {
    const matchesCategory = category === "All" || item.category === category;
    const matchesQuery =
      !query ||
      item.title.toLowerCase().includes(query) ||
      item.source.toLowerCase().includes(query);
    return matchesCategory && matchesQuery;
  });

  if (filtered.length === 0) {
    container.innerHTML =
      "<p>No stories found yet. Try Refresh or run the live server to fetch the latest feeds.</p>";
    return;
  }

  filtered.forEach((item) => {
    const clone = template.content.cloneNode(true);
    clone.querySelector(".source").textContent = item.source;
    clone.querySelector(".category").textContent = item.category;
    clone.querySelector(".title").textContent = item.title;
    clone.querySelector(".summary").textContent =
      item.summary || "Summary not available.";
    clone.querySelector(".published").textContent = formatDate(item.published);
    const link = clone.querySelector(".link");
    link.href = item.link;
    container.appendChild(clone);
  });
};

const loadFeed = async () => {
  try {
    const response = await fetch("combined.json", { cache: "no-store" });
    if (!response.ok) {
      throw new Error("Unable to load combined feed");
    }
    const data = await response.json();
    allItems = data.items || [];
    const failures = data.failures || [];

    const categories = ["All", ...new Set(allItems.map((item) => item.category))];
    categoryFilter.innerHTML = "";
    categories.forEach((category) => {
      const option = document.createElement("option");
      option.value = category;
      option.textContent = category;
      categoryFilter.appendChild(option);
    });

    lastUpdated.textContent = formatDate(data.generated_at);
    if (failures.length > 0) {
      const list = failures.map((item) => item.name).join(", ");
      feedStatus.innerHTML = `<div class="warning">Some feeds could not be reached: ${list}. Check your network if the list stays empty.</div>`;
      feedStatus.classList.remove("hidden");
    } else {
      feedStatus.textContent = "";
      feedStatus.classList.add("hidden");
    }
    renderItems();
  } catch (error) {
    container.innerHTML =
      "<p>Unable to load the feed. Start the live server to fetch and serve combined.json.</p>";
    feedStatus.innerHTML =
      "<div class=\"warning\">Unable to reach the feed endpoint. Make sure the live server is running.</div>";
    feedStatus.classList.remove("hidden");
  }
};

categoryFilter.addEventListener("change", renderItems);
searchInput.addEventListener("input", renderItems);
refreshButton.addEventListener("click", loadFeed);

loadFeed();

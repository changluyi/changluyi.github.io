---
layout: page
title: 科技日报
permalink: /daily/
---

<div class="category-page">
  {% assign editions = site.posts | where: "daily_digest", true %}
  {% if editions.size > 0 %}
  <div class="category-list">
    {% for edition in editions %}
    <div class="category-item">
      <h2><a href="{{ edition.url | relative_url }}">{{ edition.title | escape }}</a></h2>
      <span class="post-date">{{ edition.date | date: "%Y-%m-%d" }}</span>
    </div>
    {% endfor %}
  </div>
  {% else %}
  <p class="category-empty">首期日报发布后会在这里归档。</p>
  {% endif %}
</div>

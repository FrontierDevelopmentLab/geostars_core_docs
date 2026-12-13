(function () {
  'use strict';

  /* 1. Wrap markdown tables for horizontal scroll without clipping */
  function enhanceTables() {
    document.querySelectorAll('.prose table').forEach(function (table) {
      if (table.parentElement && table.parentElement.classList.contains('table-scroll')) {
        return;
      }
      var wrap = document.createElement('div');
      wrap.className = 'table-scroll';
      wrap.setAttribute('tabindex', '0');
      wrap.setAttribute('role', 'region');
      wrap.setAttribute('aria-label', 'Scrollable data table');
      table.parentNode.insertBefore(wrap, table);
      wrap.appendChild(table);
    });
  }

  /* 2. Upgrade fenced ```mermaid blocks into rendered Mermaid v11 diagrams */
  function enhanceMermaid() {
    var codeBlocks = document.querySelectorAll(
      '.prose pre > code.language-mermaid, .prose .language-mermaid pre > code'
    );
    if (!codeBlocks.length) return;

    var nodes = [];
    codeBlocks.forEach(function (codeEl) {
      var container =
        codeEl.closest('.language-mermaid.highlighter-rouge') ||
        codeEl.closest('pre');
      if (!container) return;

      var wrap = document.createElement('div');
      wrap.className = 'mermaid-wrap';
      var diagram = document.createElement('div');
      diagram.className = 'mermaid';
      diagram.textContent = codeEl.textContent;
      wrap.appendChild(diagram);
      container.parentNode.replaceChild(wrap, container);
      nodes.push(diagram);
    });

    if (typeof window.mermaid !== 'undefined' && nodes.length) {
      window.mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'strict',
        theme: 'base',
        themeVariables: {
          primaryColor: '#e0f2fe',
          primaryTextColor: '#1a2430',
          primaryBorderColor: '#0369a1',
          lineColor: '#5b6775',
          secondaryColor: '#f1ede4',
          tertiaryColor: '#faf7f1',
          fontFamily: "'DM Sans', system-ui, sans-serif",
          fontSize: '14px'
        }
      });
      window.mermaid.run({ nodes: nodes });
    }
  }

  /* 3. Add copy-to-clipboard buttons to fenced code blocks */
  function enhanceCodeBlocks() {
    if (!navigator.clipboard) return;
    document.querySelectorAll('.prose div.highlighter-rouge, .prose > pre').forEach(function (block) {
      var pre = block.tagName === 'PRE' ? block : block.querySelector('pre');
      if (!pre || block.closest('.mermaid-wrap')) return;
      if (block.parentElement && block.parentElement.classList.contains('code-block-wrap')) return;

      var wrap = document.createElement('div');
      wrap.className = 'code-block-wrap';
      block.parentNode.insertBefore(wrap, block);
      wrap.appendChild(block);

      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'copy-code-btn';
      btn.textContent = 'Copy';
      btn.setAttribute('aria-label', 'Copy code block to clipboard');

      btn.addEventListener('click', function () {
        var code = pre.querySelector('code') ? pre.querySelector('code').innerText : pre.innerText;
        navigator.clipboard.writeText(code).then(function () {
          btn.textContent = 'Copied';
          window.setTimeout(function () {
            btn.textContent = 'Copy';
          }, 1600);
        });
      });

      wrap.appendChild(btn);
    });
  }

  /* 4. Build sticky "On this page" table of contents from h2/h3 headings */
  function buildToc() {
    var tocNav = document.getElementById('page-toc');
    if (!tocNav) return;

    var headings = Array.prototype.slice.call(
      document.querySelectorAll('.prose h2[id], .prose h3[id]')
    );
    if (!headings.length) {
      var card = tocNav.closest('.toc-card');
      if (card) card.style.display = 'none';
      return;
    }

    var linksById = {};
    headings.forEach(function (h) {
      if (h.textContent.trim().toLowerCase() === 'table of contents') return;
      var a = document.createElement('a');
      a.href = '#' + h.id;
      a.textContent = h.textContent.trim();
      a.className = h.tagName === 'H3' ? 'toc-h3' : 'toc-h2';
      tocNav.appendChild(a);
      linksById[h.id] = a;
    });

    /* Collapse TOC by default on small viewports */
    if (window.matchMedia('(max-width: 1024px)').matches) {
      var details = tocNav.closest('details');
      if (details) details.removeAttribute('open');
    }

    if (!('IntersectionObserver' in window)) return;
    var activeId = null;
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            var id = entry.target.id;
            if (linksById[id] && activeId !== id) {
              if (activeId && linksById[activeId]) {
                linksById[activeId].classList.remove('is-active');
              }
              linksById[id].classList.add('is-active');
              activeId = id;
            }
          }
        });
      },
      { rootMargin: '-80px 0px -70% 0px', threshold: 0 }
    );

    headings.forEach(function (h) {
      if (linksById[h.id]) observer.observe(h);
    });
  }

  function init() {
    enhanceMermaid();
    enhanceTables();
    enhanceCodeBlocks();
    buildToc();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();

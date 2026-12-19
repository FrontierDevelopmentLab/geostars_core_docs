(function () {
  'use strict';

  /* 1. Wrap markdown tables for horizontal scroll without breaking page width */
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

  /* 2. Upgrade fenced ```mermaid blocks into rendered Mermaid v11 diagrams inside #F8FAFC light-frame */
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
      wrap.className = 'mermaid-wrap light-frame';
      var diagram = document.createElement('pre');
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
          primaryColor: '#E6FAF7',
          primaryBorderColor: '#0F766E',
          primaryTextColor: '#0F172A',
          lineColor: '#334155',
          secondaryColor: '#E0F2FE',
          tertiaryColor: '#F1F5F9',
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: '13px'
        },
        flowchart: {
          htmlLabels: false,
          curve: 'basis',
          padding: 16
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

  /* 4. Style canonical GeoSTARS check codes (e.g. INT-01, ENT-03, CAL-04, LIT-00..07) */
  function enhanceCheckCodes() {
    var checkCodeRe = /^[A-Z]{3}-\d{2}(?:\.\.\d{2})?$/;
    document.querySelectorAll('.prose code').forEach(function (el) {
      if (el.closest('pre')) return;
      var text = el.textContent.trim();
      if (checkCodeRe.test(text)) {
        el.classList.add('check-code');
      }
    });
  }

  /* 5. Classify note / caveat blockquotes without altering prose */
  function enhanceCallouts() {
    document.querySelectorAll('.prose blockquote').forEach(function (bq) {
      var lead = bq.textContent.trim();
      if (/^(?:caveat|warning|caution|important)\b/i.test(lead)) {
        bq.classList.add('callout--amber');
      } else if (/^(?:note|tip|reference)\b/i.test(lead)) {
        bq.classList.add('callout--note');
      }
    });
  }

  /* 6. Guard wide inline MathJax expressions against horizontal overflow without adding scrollbars to short symbols */
  function enhanceInlineMath() {
    function checkOverflow() {
      var card = document.querySelector('.doc-card');
      if (!card) return;
      var cardRect = card.getBoundingClientRect();
      var maxInlineWidth = Math.max(200, cardRect.width - 48);
      document.querySelectorAll('.prose mjx-container:not([display="true"])').forEach(function (el) {
        el.classList.remove('mjx-scroll');
        var parentW = el.parentElement ? el.parentElement.clientWidth : maxInlineWidth;
        var limit = Math.min(maxInlineWidth, parentW > 0 ? parentW : maxInlineWidth);
        if (el.getBoundingClientRect().width > limit - 4) {
          el.classList.add('mjx-scroll');
        }
      });
    }

    function hookMathJax() {
      if (window.MathJax && window.MathJax.startup && window.MathJax.startup.promise) {
        window.MathJax.startup.promise.then(checkOverflow);
      } else {
        window.setTimeout(checkOverflow, 1200);
      }
    }

    hookMathJax();
    window.addEventListener('resize', checkOverflow);
  }

  /* 7. Build sticky "On this page" table of contents from h2/h3 headings */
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
    var firstId = null;
    headings.forEach(function (h) {
      if (h.textContent.trim().toLowerCase() === 'table of contents') return;
      var a = document.createElement('a');
      a.href = '#' + h.id;
      a.textContent = h.textContent.trim();
      a.className = h.tagName === 'H3' ? 'toc-h3' : 'toc-h2';
      tocNav.appendChild(a);
      linksById[h.id] = a;
      if (!firstId) firstId = h.id;
    });

    /* Collapse TOC by default on small viewports */
    if (window.matchMedia('(max-width: 1024px)').matches) {
      var details = tocNav.closest('details');
      if (details) details.removeAttribute('open');
    }

    if (!('IntersectionObserver' in window)) return;
    var activeId = firstId;
    if (activeId && linksById[activeId]) {
      linksById[activeId].classList.add('is-active');
    }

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
      { rootMargin: '-84px 0px -70% 0px', threshold: 0 }
    );

    headings.forEach(function (h) {
      if (linksById[h.id]) observer.observe(h);
    });
  }

  function init() {
    enhanceMermaid();
    enhanceTables();
    enhanceCodeBlocks();
    enhanceCheckCodes();
    enhanceCallouts();
    enhanceInlineMath();
    buildToc();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();

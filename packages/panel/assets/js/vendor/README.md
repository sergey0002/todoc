# Vendored: vis-network

- **Файл:** `vis-network.min.js` = `vis-network@10.1.5` → `dist/vis-network.esm.min.js`
- **Источник:** https://registry.npmjs.org/vis-network/-/vis-network-10.1.5.tgz
- **Лицензия:** Apache-2.0 (заголовок сохранён в файле)
- **Почему ESM-сборка:** самодостаточный бандл (vis-data, vis-util, hammerjs,
  keycharm, uuid вшиты), именованные экспорты `Network`/`DataSet`. UMD-сборка
  того же пакета требует глобальных пиров и в панель не годится.
- **Подключение (views/graph.js):** динамический импорт; при недоступном canvas
  (нет 2D-контекста) vis падает внутри конструктора — вид ловит и рисует
  табличный fallback (D15). Файл вендорится целиком, правки запрещены.

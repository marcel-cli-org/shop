Autoshop
========

[[_TOC_]]

Einfacher WebShop implementiert als Microservice-Applikation.

Dies Applikation kann mehrmals gestartet werden.

Version 1.0.0
-------------

**Images builden und Applikation ausführen**

    podman compose up --build

**Testen mittels**
* [http://localhost:8080](http://localhost:8080)

**Container Images in Registry abstellen**

    podman push registry.gitlab.com/ch-mc-b/autoshop-ms/app/shop/customer:1.0.0
    podman push registry.gitlab.com/ch-mc-b/autoshop-ms/app/shop/catalog:1.0.0
    podman push registry.gitlab.com/ch-mc-b/autoshop-ms/app/shop/order:1.0.0
    podman push registry.gitlab.com/ch-mc-b/autoshop-ms/app/shop/shop:1.0.0
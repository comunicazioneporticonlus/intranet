# Intranet | Cooperativa Sociale Il Portico

Repository dei componenti web pubblici da incorporare nella intranet SharePoint.

## Componenti
- [News](news/) - carosello automatico delle ultime cinque notizie dal sito WordPress www.porticonlus.it.

## GitHub Pages
Aprire **Settings > Pages**, impostare **Deploy from a branch**, ramo **main** e directory **/(root)**.

Dopo la pubblicazione, il carosello sara disponibile a:
https://comunicazioneporticonlus.github.io/intranet/news/

## Inserimento in SharePoint
Nella pagina Comunicazioni.aspx, selezionare **Modifica**, aggiungere la web part **Incorpora** e inserire l'URL pubblicato. Il dominio deve essere autorizzato nell'impostazione di incorporamento di SharePoint.

## Sicurezza
Questo repository e pubblico. Non inserire documenti interni, dati personali, credenziali o contenuti riservati. I documenti aziendali restano nelle librerie protette SharePoint.

## Verifiche
Controllare l'API WordPress e le autorizzazioni CORS, l'incorporamento in iframe e la visualizzazione da desktop e smartphone.

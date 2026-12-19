#!/usr/bin/python3

####################################################################################
#
#  Copyright (c) 2023-2026 Piotr Jochymek
#
#  MIT License
#
#  Permission is hereby granted, free of charge, to any person obtaining a copy
#  of this software and associated documentation files (the "Software"), to deal
#  in the Software without restriction, including without limitation the rights
#  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#  copies of the Software, and to permit persons to whom the Software is
#  furnished to do so, subject to the following conditions:
#
#  The above copyright notice and this permission notice shall be included in all
#  copies or substantial portions of the Software.
#
#  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#  SOFTWARE.
#
####################################################################################

from locale import getlocale

class LANGUAGES:
    lang_id='en'
    lang_dict={'Polski':'pl','English':'en','Español':'es','Русский':'ru','Deutsch':'de','Italiano':'it','Français':'fr'}

    STR_DICT={
        'Command-line tools for creating, searching, decoding, and importing records.': {
            'pl': 'Narzędzia wiersza poleceń do tworzenia, wyszukiwania, dekodowania i importowania rekordów.',
            'es': 'Herramientas de línea de comandos para crear, buscar, decodificar e importar registros.',
            'ru': 'Инструменты командной строки для создания, поиска, декодирования и импорта записей.',
            'de': 'Befehlszeilenwerkzeuge zum Erstellen, Suchen, Dekodieren und Importieren von Datensätzen.',
            'it': 'Strumenti da riga di comando per creare, cercare, decodificare e importare record.',
            'fr': 'Outils en ligne de commande pour créer, rechercher, décoder et importer des enregistrements.'
        },
        'Commands': {
            'pl': 'Polecenia',
            'es': 'Comandos',
            'ru': 'Команды',
            'de': 'Befehle',
            'it': 'Comandi',
            'fr': 'Commandes'
        },
        'scan a path and create a Librer record': {
            'pl': 'zeskanuj ścieżkę i utwórz rekord Librer',
            'es': 'explora una ruta y crea un registro Librer',
            'ru': 'просканировать путь и создать запись Librer',
            'de': 'einen Pfad scannen und einen Librer-Datensatz erstellen',
            'it': 'scansiona un percorso e crea un record Librer',
            'fr': 'parcourir un chemin et créer un enregistrement Librer'
        },
        'Create a record by scanning the path configured in the communication directory.': {
            'pl': 'Utwórz rekord, skanując ścieżkę skonfigurowaną w katalogu komunikacyjnym.',
            'es': 'Crea un registro explorando la ruta configurada en el directorio de comunicación.',
            'ru': 'Создаёт запись, сканируя путь, заданный в каталоге обмена.',
            'de': 'Erstellt einen Datensatz durch Scannen des im Kommunikationsverzeichnis angegebenen Pfads.',
            'it': 'Crea un record scansionando il percorso configurato nella directory di comunicazione.',
            'fr': 'Crée un enregistrement en parcourant le chemin configuré dans le répertoire de communication.'
        },
        'search a Librer record': {
            'pl': 'wyszukaj dane w rekordzie Librer',
            'es': 'busca en un registro Librer',
            'ru': 'выполнить поиск в записи Librer',
            'de': 'einen Librer-Datensatz durchsuchen',
            'it': 'cerca in un record Librer',
            'fr': 'rechercher dans un enregistrement Librer'
        },
        'Search one record using parameters from librer.search.json in the communication directory.': {
            'pl': 'Wyszukaj w rekordzie według parametrów z pliku librer.search.json w katalogu komunikacyjnym.',
            'es': 'Busca en un registro con los parámetros de librer.search.json en el directorio de comunicación.',
            'ru': 'Выполняет поиск в записи по параметрам из librer.search.json в каталоге обмена.',
            'de': 'Durchsucht einen Datensatz anhand der Parameter aus librer.search.json im Kommunikationsverzeichnis.',
            'it': 'Cerca in un record usando i parametri di librer.search.json nella directory di comunicazione.',
            'fr': 'Recherche dans un enregistrement selon les paramètres de librer.search.json dans le répertoire de communication.'
        },
        'convert a record into readable JSON': {
            'pl': 'przekonwertuj rekord do czytelnego JSON',
            'es': 'convierte un registro a JSON legible',
            'ru': 'преобразовать запись в читаемый JSON',
            'de': 'einen Datensatz in lesbares JSON umwandeln',
            'it': 'converti un record in JSON leggibile',
            'fr': 'convertir un enregistrement en JSON lisible'
        },
        'Decode the record header, filesystem entries, and custom data into an indented UTF-8 JSON document.': {
            'pl': 'Zapisuje nagłówek rekordu, wpisy systemu plików i dane własne w czytelnym dokumencie JSON UTF-8.',
            'es': 'Guarda la cabecera, las entradas del sistema de archivos y los datos personalizados en un documento JSON UTF-8 legible.',
            'ru': 'Сохраняет заголовок записи, элементы файловой системы и пользовательские данные в читаемый документ JSON UTF-8.',
            'de': 'Speichert Datensatzkopf, Dateisystemeinträge und benutzerdefinierte Daten als eingerücktes UTF-8-JSON-Dokument.',
            'it': 'Salva intestazione, voci del file system e dati personalizzati in un documento JSON UTF-8 leggibile.',
            'fr': 'Enregistre l’en-tête, les entrées du système de fichiers et les données personnalisées dans un document JSON UTF-8 lisible.'
        },
        'import a Librer record, converting older supported versions': {
            'pl': 'zaimportuj rekord Librer, konwertując obsługiwane starsze wersje',
            'es': 'importa un registro Librer y convierte las versiones antiguas compatibles',
            'ru': 'импортировать запись Librer с преобразованием поддерживаемых старых версий',
            'de': 'einen Librer-Datensatz importieren und unterstützte ältere Versionen konvertieren',
            'it': 'importa un record Librer convertendo le versioni precedenti supportate',
            'fr': 'importer un enregistrement Librer en convertissant les anciennes versions prises en charge'
        },
        'Copy a Librer record into a destination path and append an import event to its history.': {
            'pl': 'Kopiuje rekord Librer do lokalizacji docelowej i dopisuje zdarzenie importu do jego historii.',
            'es': 'Copia un registro Librer en la ruta de destino y añade un evento de importación a su historial.',
            'ru': 'Копирует запись Librer в целевой путь и добавляет событие импорта в её историю.',
            'de': 'Kopiert einen Librer-Datensatz an den Zielpfad und ergänzt dessen Verlauf um einen Importeintrag.',
            'it': 'Copia un record Librer nel percorso di destinazione e aggiunge un evento di importazione alla cronologia.',
            'fr': 'Copie un enregistrement Librer vers le chemin cible et ajoute un événement d’importation à son historique.'
        },
        'import a VVV pipe-delimited CSV catalog': {
            'pl': 'zaimportuj katalog VVV z pliku CSV rozdzielanego znakiem |',
            'es': 'importa un catálogo VVV desde un CSV delimitado por |',
            'ru': 'импортировать каталог VVV из CSV с разделителем |',
            'de': 'einen VVV-Katalog aus einer durch | getrennten CSV-Datei importieren',
            'it': 'importa un catalogo VVV da un CSV delimitato da |',
            'fr': 'importer un catalogue VVV depuis un CSV séparé par |'
        },
        'Import every volume found in a VVV CSV file as a separate record.': {
            'pl': 'Importuje każdy wolumin znaleziony w pliku VVV CSV jako osobny rekord.',
            'es': 'Importa cada volumen del archivo CSV de VVV como un registro independiente.',
            'ru': 'Импортирует каждый том из CSV-файла VVV как отдельную запись.',
            'de': 'Importiert jedes in der VVV-CSV-Datei gefundene Volume als separaten Datensatz.',
            'it': 'Importa ogni volume trovato nel CSV VVV come record separato.',
            'fr': 'Importe chaque volume trouvé dans le fichier CSV VVV comme enregistrement distinct.'
        },
        'import a Cathy CAF catalog': {
            'pl': 'zaimportuj katalog Cathy w formacie CAF',
            'es': 'importa un catálogo Cathy en formato CAF',
            'ru': 'импортировать каталог Cathy в формате CAF',
            'de': 'einen Cathy-Katalog im CAF-Format importieren',
            'it': 'importa un catalogo Cathy in formato CAF',
            'fr': 'importer un catalogue Cathy au format CAF'
        },
        'Import one Cathy CAF catalog into a Librer record.': {
            'pl': 'Importuje jeden katalog Cathy CAF do rekordu Librer.',
            'es': 'Importa un catálogo Cathy CAF en un registro Librer.',
            'ru': 'Импортирует один каталог Cathy CAF в запись Librer.',
            'de': 'Importiert einen Cathy-CAF-Katalog in einen Librer-Datensatz.',
            'it': 'Importa un catalogo Cathy CAF in un record Librer.',
            'fr': 'Importe un catalogue Cathy CAF dans un enregistrement Librer.'
        },
        'import a Where Is It? XML report': {
            'pl': 'zaimportuj raport XML z programu Where Is It?',
            'es': 'importa un informe XML de Where Is It?',
            'ru': 'импортировать XML-отчёт Where Is It?',
            'de': 'einen Where-Is-It?-XML-Bericht importieren',
            'it': 'importa un report XML di Where Is It?',
            'fr': 'importer un rapport XML de Where Is It?'
        },
        'Import one Where Is It? XML report into a Librer record.': {
            'pl': 'Importuje jeden raport XML z programu Where Is It? do rekordu Librer.',
            'es': 'Importa un informe XML de Where Is It? en un registro Librer.',
            'ru': 'Импортирует один XML-отчёт Where Is It? в запись Librer.',
            'de': 'Importiert einen Where-Is-It?-XML-Bericht in einen Librer-Datensatz.',
            'it': 'Importa un report XML di Where Is It? in un record Librer.',
            'fr': 'Importe un rapport XML de Where Is It? dans un enregistrement Librer.'
        },
        'output Librer record path': {
            'pl': 'ścieżka wyjściowa rekordu Librer',
            'es': 'ruta de salida del registro Librer',
            'ru': 'путь для создаваемой записи Librer',
            'de': 'Ausgabepfad des Librer-Datensatzes',
            'it': 'percorso di output del record Librer',
            'fr': 'chemin de sortie de l’enregistrement Librer'
        },
        'directory containing librer.create.json and the abort signal': {
            'pl': 'katalog zawierający librer.create.json i plik sygnału przerwania',
            'es': 'directorio con librer.create.json y la señal de cancelación',
            'ru': 'каталог с librer.create.json и файлом сигнала отмены',
            'de': 'Verzeichnis mit librer.create.json und dem Abbruchsignal',
            'it': 'directory contenente librer.create.json e il segnale di interruzione',
            'fr': 'répertoire contenant librer.create.json et le signal d’annulation'
        },
        'record to search': {
            'pl': 'przeszukiwany rekord',
            'es': 'registro que se va a buscar',
            'ru': 'запись для поиска',
            'de': 'zu durchsuchender Datensatz',
            'it': 'record da cercare',
            'fr': 'enregistrement à rechercher'
        },
        'directory containing librer.search.json and the abort signal': {
            'pl': 'katalog zawierający librer.search.json i plik sygnału przerwania',
            'es': 'directorio con librer.search.json y la señal de cancelación',
            'ru': 'каталог с librer.search.json и файлом сигнала отмены',
            'de': 'Verzeichnis mit librer.search.json und dem Abbruchsignal',
            'it': 'directory contenente librer.search.json e il segnale di interruzione',
            'fr': 'répertoire contenant librer.search.json et le signal d’annulation'
        },
        'record to decode': {
            'pl': 'dekodowany rekord',
            'es': 'registro que se va a decodificar',
            'ru': 'запись для декодирования',
            'de': 'zu dekodierender Datensatz',
            'it': 'record da decodificare',
            'fr': 'enregistrement à décoder'
        },
        'optional internal communication directory': {
            'pl': 'opcjonalny wewnętrzny katalog komunikacyjny',
            'es': 'directorio interno de comunicación opcional',
            'ru': 'необязательный внутренний каталог обмена',
            'de': 'optionales internes Kommunikationsverzeichnis',
            'it': 'directory interna di comunicazione facoltativa',
            'fr': 'répertoire interne de communication facultatif'
        },
        'JSON output path (default: RECORD_PATH.json)': {
            'pl': 'ścieżka wyjściowa JSON (domyślnie: RECORD_PATH.json)',
            'es': 'ruta de salida JSON (por defecto: RECORD_PATH.json)',
            'ru': 'путь выходного JSON (по умолчанию: RECORD_PATH.json)',
            'de': 'JSON-Ausgabepfad (Standard: RECORD_PATH.json)',
            'it': 'percorso JSON di output (predefinito: RECORD_PATH.json)',
            'fr': 'chemin du JSON de sortie (par défaut : RECORD_PATH.json)'
        },
        'By default, writes RECORD_PATH.json next to the source record.': {
            'pl': 'Domyślnie zapisuje plik RECORD_PATH.json obok rekordu źródłowego.',
            'es': 'De forma predeterminada, escribe RECORD_PATH.json junto al registro de origen.',
            'ru': 'По умолчанию файл RECORD_PATH.json создаётся рядом с исходной записью.',
            'de': 'Standardmäßig wird RECORD_PATH.json neben dem Quelldatensatz gespeichert.',
            'it': 'Per impostazione predefinita, scrive RECORD_PATH.json accanto al record di origine.',
            'fr': 'Par défaut, écrit RECORD_PATH.json à côté de l’enregistrement source.'
        },
        'source Librer record': {
            'pl': 'źródłowy rekord Librer',
            'es': 'registro Librer de origen',
            'ru': 'исходная запись Librer',
            'de': 'Librer-Quelldatensatz',
            'it': 'record Librer di origine',
            'fr': 'enregistrement Librer source'
        },
        'destination record path; must not already exist': {
            'pl': 'docelowa ścieżka rekordu; plik nie może już istnieć',
            'es': 'ruta del registro de destino; el archivo no debe existir',
            'ru': 'путь целевой записи; файл не должен уже существовать',
            'de': 'Zielpfad des Datensatzes; die Datei darf noch nicht existieren',
            'it': 'percorso del record di destinazione; il file non deve già esistere',
            'fr': 'chemin de destination ; le fichier ne doit pas déjà exister'
        },
        'VVV CSV catalog to import': {
            'pl': 'katalog VVV CSV do zaimportowania',
            'es': 'catálogo CSV de VVV que se va a importar',
            'ru': 'CSV-каталог VVV для импорта',
            'de': 'zu importierender VVV-CSV-Katalog',
            'it': 'catalogo CSV VVV da importare',
            'fr': 'catalogue CSV VVV à importer'
        },
        'Cathy CAF catalog to import': {
            'pl': 'katalog Cathy CAF do zaimportowania',
            'es': 'catálogo Cathy CAF que se va a importar',
            'ru': 'каталог Cathy CAF для импорта',
            'de': 'zu importierender Cathy-CAF-Katalog',
            'it': 'catalogo Cathy CAF da importare',
            'fr': 'catalogue Cathy CAF à importer'
        },
        'Where Is It? XML report to import': {
            'pl': 'raport Where Is It? XML do zaimportowania',
            'es': 'informe XML de Where Is It? que se va a importar',
            'ru': 'XML-отчёт Where Is It? для импорта',
            'de': 'zu importierender Where-Is-It?-XML-Bericht',
            'it': 'report XML di Where Is It? da importare',
            'fr': 'rapport XML Where Is It? à importer'
        },
        'destination directory (default: current directory)': {
            'pl': 'katalog docelowy (domyślnie: bieżący katalog)',
            'es': 'directorio de destino (por defecto: directorio actual)',
            'ru': 'целевой каталог (по умолчанию: текущий каталог)',
            'de': 'Zielverzeichnis (Standard: aktuelles Verzeichnis)',
            'it': 'directory di destinazione (predefinita: directory corrente)',
            'fr': 'répertoire de destination (par défaut : répertoire courant)'
        },
        'override the generated record label': {
            'pl': 'nadpisz wygenerowaną etykietę rekordu',
            'es': 'sustituye la etiqueta generada del registro',
            'ru': 'переопределить автоматически созданную метку записи',
            'de': 'die automatisch erzeugte Datensatzbezeichnung überschreiben',
            'it': 'sostituisce l’etichetta generata del record',
            'fr': 'remplacer le libellé généré de l’enregistrement'
        },
        'compression level from 0 to 22 (default: 9)': {
            'pl': 'poziom kompresji od 0 do 22 (domyślnie: 9)',
            'es': 'nivel de compresión de 0 a 22 (por defecto: 9)',
            'ru': 'уровень сжатия от 0 до 22 (по умолчанию: 9)',
            'de': 'Komprimierungsstufe von 0 bis 22 (Standard: 9)',
            'it': 'livello di compressione da 0 a 22 (predefinito: 9)',
            'fr': 'niveau de compression de 0 à 22 (par défaut : 9)'
        },
        'Example:': {
            'pl': 'Przykład:',
            'es': 'Ejemplo:',
            'ru': 'Пример:',
            'de': 'Beispiel:',
            'it': 'Esempio:',
            'fr': 'Exemple :'
        },
        'Separate record per each disk (not recommended)': {
            'pl': 'Oddzielny rekord dla każdego dysku (nie rekomendowane)',
            'es': 'Registro separado por cada disco (no recomendado)',
            'ru': 'Отдельная запись для каждого диска (не рекомендуется)',
            'de': 'Getrennte Aufzeichnung für jede Festplatte (nicht empfohlen)',
            'it': 'Registrazione separata per ogni disco (non consigliato)',
            'fr': 'Enregistrement séparé pour chaque disque (non recommandé)'
        },
        '(Records assigned to group will remain untouched)': {
            'pl': '(Rekordy z grupy pozostaną nienaruszone)',
            'es': '(Los registros asignados al grupo permanecerán intactos)',
            'ru': '(Записи, назначенные группе, останутся нетронутыми)',
            'de': '(Auf Gruppen zugewiesene Datensätze bleiben unverändert)',
            'it': '(I record assegnati al gruppo rimarranno intatti)',
            'fr': '(Les enregistrements affectés au groupe resteront intacts)'
        },
        '(for Custom Data)': {
            'pl': '(Dla Danych Użytkownika)',
            'es': '(Para Datos del Usuario)',
            'ru': '(Для данных пользователя)',
            'de': '(Für Benutzerdaten)',
            'it': '(Per Dati dell\'Utente)',
            'fr': '(Pour les Données Utilisateur)'
        },
        'ABORT_PROGRESS_TOOLTIP': {
            'en': 'Use if CDE has no timeout set and seems like stuck.\nCD of only single file will be incomplete.\nCDE will continue.\n\nAvailable only for single thread mode.',
            'pl': 'Użyj, jeśli ekstraktor CDE nie ma ustawionego limitu czasu i wygląda na zawieszony.\nDane z pojedynczego pliku będą niekompletne.\nCDE będzie kontynuować pracę.\n\nDostępne tylko w trybie jednowątkowym.',
            'es': 'Úselo si CDE no tiene tiempo de espera configurado y parece estar atascado.\nEl CD de un solo archivo estará incompleto.\nCDE continuará.\n\nDisponible solo en modo de un solo hilo.',
            'ru': 'Используйте, если у CDE не установлен тайм-аут, и кажется, что программа зависла.\nCD только одного файла будет неполным.\nCDE продолжит.\n\nДоступно только в однопоточном режиме.',
            'de': 'Verwenden, wenn für CDE kein Zeitlimit festgelegt ist und es festzuhängen scheint.\nDie Daten einer einzelnen Datei bleiben unvollständig.\nCDE wird fortgesetzt.\n\nNur im Einzelthreadmodus verfügbar.',
            'it': 'Usalo se CDE non ha un timeout impostato e sembra bloccato.\nIl CD di un singolo file sarà incompleto.\nCDE continuerà.\n\nDisponibile solo in modalità a singolo thread.',
            'fr': 'À utiliser si aucun délai maximal n’est défini pour CDE et si le programme semble bloqué.\nLes données d’un seul fichier seront incomplètes.\nCDE continuera de fonctionner.\n\nDisponible uniquement en mode à un seul thread.'
        },
        'Abort': {
            'pl': 'Przerwij',
            'es': 'Abortar',
            'ru': 'Прервать',
            'de': 'Abbrechen',
            'it': 'Annulla',
            'fr': 'Annuler'
        },
        'Abort loading.': {
            'pl': 'Przerwij ładowanie',
            'es': 'Abortar carga.',
            'ru': 'Прервать загрузку.',
            'de': 'Laden abbrechen.',
            'it': 'Annulla il caricamento.',
            'fr': 'Annuler le chargement.'
        },
        'Abort pressed ...': {
            'pl': 'Użyto "Przerwij" ...',
            'es': 'Se presionó "Abortar"...',
            'ru': 'Нажата кнопка "Прервать"...',
            'de': '"Abbrechen" gedrückt...',
            'it': 'Premuto "Annulla"...',
            'fr': 'Bouton "Annuler" pressé...'
        },
        'Abort searching.': {
            'pl': 'Przerwij szukanie.',
            'es': 'Abortar búsqueda.',
            'ru': 'Прервать поиск.',
            'de': 'Suche abbrechen.',
            'it': 'Annulla la ricerca.',
            'fr': 'Annuler la recherche.'
        },
        'Search options': {
            'pl': 'Opcje wyszukiwania',
            'es': 'Opciones de búsqueda',
            'ru': 'Параметры поиска',
            'de': 'Suchoptionen',
            'it': 'Opzioni di ricerca',
            'fr': 'Options de recherche'
        },
        'Scanning': {
            'pl': 'Skanowanie',
            'es': 'Escaneo',
            'ru': 'Сканирование',
            'de': 'Scannen',
            'it': 'Scansione',
            'fr': 'Analyse'
        },
        'Close dialog after searching': {
            'pl': 'Zamknij okno dialogowe po zakończeniu wyszukiwania.',
            'es': 'Cerrar el diálogo después de la búsqueda.',
            'ru': 'Закрыть диалог после поиска.',
            'de': 'Dialog nach der Suche schließen.',
            'it': 'Chiudi la finestra di dialogo dopo la ricerca.',
            'fr': 'Fermer la boîte de dialogue après la recherche.'
        },
        'Show search results dialog after searching': {
            'pl': 'Pokaż okno wyników wyszukiwania po zakończeniu wyszukiwania.',
            'es': 'Mostrar el diálogo de resultados de búsqueda después de la búsqueda.',
            'ru': 'Показать диалог результатов поиска после поиска.',
            'de': 'Suchergebnisdialog nach der Suche anzeigen.',
            'it': 'Mostra la finestra dei risultati della ricerca al termine della ricerca.',
            'fr': 'Afficher la boîte de dialogue des résultats de recherche après la recherche.'
        },
        'Expand records in search results': {
            'pl': 'Rozwijaj rekordy w wynikach wyszukiwania.',
            'es': 'Expandir registros en los resultados de búsqueda.',
            'ru': 'Разворачивать записи в результатах поиска.',
            'de': 'Datensätze in den Suchergebnissen erweitern.',
            'it': 'Espandi i record nei risultati di ricerca.',
            'fr': 'Développer les enregistrements dans les résultats de recherche.'
        },
        'Files': {
            'pl': 'Pliki',
            'es': 'Archivos',
            'ru': 'Файлы',
            'de': 'Dateien',
            'it': 'File',
            'fr': 'Fichiers'
        },
        'Folders': {
            'pl': 'Katalogi',
            'es': 'Carpetas',
            'ru': 'Папки',
            'de': 'Ordner',
            'it': 'Cartelle',
            'fr': 'Dossiers'
        },
        'Kind': {
            'pl': 'Typ',
            'es': 'Tipo',
            'ru': 'Вид',
            'de': 'Art',
            'it': 'Tipo',
            'fr': 'Type'
        },
        'Clear results': {
            'pl': 'Wyczyść wyniki',
            'es': 'Borrar resultados',
            'ru': 'Очистить результаты',
            'de': 'Ergebnisse löschen',
            'it': 'Cancella i risultati',
            'fr': 'Effacer les résultats'
        },
        'Another search': {
            'pl': 'Kolejne wyszukiwanie',
            'es': 'Otra búsqueda',
            'ru': 'Новый поиск',
            'de': 'Erneute Suche',
            'it': 'Un’altra ricerca',
            'fr': 'Une autre recherche'
        },
        'Abort single file': {
            'pl': 'Przerwij plik',
            'es': 'Abortar archivo único',
            'ru': 'Прервать одиночный файл',
            'de': 'Einzelne Datei abbrechen',
            'it': 'Annulla il singolo file',
            'fr': 'Annuler le fichier unique'
        },
        'Abort single pressed ...': {
            'pl': 'Zastosowano przerwanie ...',
            'es': 'Se presionó la interrupción ...',
            'ru': 'Применено прерывание ...',
            'de': 'Unterbrechung angewendet ...',
            'it': 'Interruzione applicata ...',
            'fr': 'Interruption appliquée ...'
        },
        'About': {
            'pl': 'O programie',
            'es': 'Acerca de',
            'ru': 'О программе',
            'de': 'Über',
            'it': 'Info',
            'fr': 'À propos'
        },
        'Add paths to scan.': {
            'pl': 'Dodaj ścieżki do skanowania',
            'es': 'Agregar rutas para escanear.',
            'ru': 'Добавить пути для сканирования.',
            'de': 'Pfad zum Scannen hinzufügen.',
            'it': 'Aggiungi percorsi da scansionare.',
            'fr': 'Ajouter des chemins à analyser.'
        },
        'Invalid scan path': {
            'pl': 'Nieprawidłowa ścieżka skanowania',
            'es': 'Ruta de escaneo no válida',
            'ru': 'Недопустимый путь сканирования',
            'de': 'Ungültiger Scanpfad',
            'it': 'Percorso di scansione non valido',
            'fr': 'Chemin d’analyse invalide'
        },
        'The scan path does not exist or is not a directory.': {
            'pl': 'Ścieżka skanowania nie istnieje lub nie jest katalogiem.',
            'es': 'La ruta de escaneo no existe o no es un directorio.',
            'ru': 'Путь сканирования не существует или не является каталогом.',
            'de': 'Der Scanpfad ist nicht vorhanden oder kein Verzeichnis.',
            'it': 'Il percorso di scansione non esiste o non è una cartella.',
            'fr': 'Le chemin d’analyse n’existe pas ou n’est pas un dossier.'
        },
        'Alias record name': {
            'pl': 'Alias nazwy rekordu',
            'es': 'Nombre alias del registro',
            'ru': 'Псевдоним имени записи',
            'de': 'Alias des Datensatznamens',
            'it': 'Nome alias del record',
            'fr': 'Nom alias de l\'enregistrement'
        },
        'All Files': {
            'pl': 'Wszystkie pliki',
            'es': 'Todos los archivos',
            'ru': 'Все файлы',
            'de': 'Alle Dateien',
            'it': 'Tutti i file',
            'fr': 'Tous les fichiers'
        },
        'All records': {
            'pl': 'Wszystkie rekordy',
            'es': 'Todos los registros',
            'ru': 'Все записи',
            'de': 'Alle Datensätze',
            'it': 'Tutti i record',
            'fr': 'Tous les enregistrements'
        },
        'All records in repository': {
            'pl': 'Wszystkie rekordy w repozytorium',
            'es': 'Todos los registros en el repositorio',
            'ru': 'Все записи в репозитории',
            'de': 'Alle Datensätze im Repository',
            'it': 'Tutti i record nel repository',
            'fr': 'Tous les enregistrements dans le référentiel'
        },
        'Any correct Custom Data': {
            'pl': 'Jakiekolwiek poprawne dane Użytkownika',
            'es': 'Cualquier dato de usuario correcto',
            'ru': 'Любые правильные данные пользователя',
            'de': 'Irgendeine korrekte Benutzerdaten',
            'it': 'Qualsiasi dato utente corretto',
            'fr': 'Données utilisateur correctes'
        },
        'Assign record to group ...': {
            'pl': 'Przypisz rekord do grupy ...',
            'es': 'Asignar registro al grupo ...',
            'ru': 'Назначить запись в группу ...',
            'de': 'Datensatz der Gruppe zuweisen ...',
            'it': 'Assegna record al gruppo ...',
            'fr': 'Attribuer un enregistrement au groupe ...'
        },
        'Assign record to group:': {
            'pl': 'Przypisz rekord do grupy',
            'es': 'Asignar registro al grupo:',
            'ru': 'Назначить запись в группу:',
            'de': 'Datensatz der Gruppe zuweisen:',
            'it': 'Assegna record al gruppo:',
            'fr': 'Attribuer un enregistrement au groupe:'
        },
        'Assign to group': {
            'pl': 'Przypisz do grupy',
            'es': 'Asignar al grupo',
            'ru': 'Назначить в группу',
            'de': 'Gruppe zuweisen',
            'it': 'Assegna al gruppo',
            'fr': 'Attribuer au groupe'
        },
        'Bash Files':{
            'pl':'Pliki Bash',
            'es':'Archivos Bash',
            'ru':'Файлы Bash',
            'de':'Bash-Dateien',
            'it':'File Bash',
            'fr':'Fichiers Bash',
        },
        'Bat Files':{
            'pl':'Pliki bat',
            'es':'Archivos bat',
            'ru':'Bat-файлы',
            'de':'Bat-Dateien',
            'it':'File bat',
            'fr':'Fichiers bat',
        },
        'Binding (another device)':{
            'pl':'Dowiązanie (inne urządzenie)',
            'es':'Vinculación (otro dispositivo)',
            'ru':'Привязка (другие устройства)',
            'de':'Bindung (anderes Gerät)',
            'it':'Binding (altro dispositivo)',
            'fr':'Liaison (autre appareil)',
        },
        'By fuzzy match':{
            'pl':'Poprzez dopasowanie rozmyte',
            'es':'Por coincidencia difusa',
            'ru':'По нечеткому совпадению',
            'de':'Durch unscharfe Übereinstimmung',
            'it':'Per corrispondenza imprecisa',
            'fr':'Par correspondance floue',
        },
        'By glob pattern':{
            'pl':'Poprzez wyrażenie "glob"',
            'es':'Por patrón glob',
            'ru':'По шаблону glob',
            'de':'Durch Glob-Muster',
            'it':'Per modello glob',
            'fr':'Par motif glob',
        },
        'By regular expression':{
            'pl':'Poprzez wyrażenie regularne',
            'es':'Por expresión regular',
            'ru':'По регулярному выражению',
            'de':'Durch regulären Ausdruck',
            'it':'Per espressione regolare',
            'fr':'Par expression régulière',
        },
        'CD extraction aborted':{
            'pl':'Przerwana ekstrakcja Danych Użytkownika',
            'es':'Extracción de Datos del Usuario abortada',
            'ru':'Извлечение пользовательских данных прервано',
            'de':'Extraktion von Benutzerdaten abgebrochen',
            'it':'Estrazione dei Dati Utente interrotta',
            'fr':'Extraction des Données Utilisateur interrompue',
        },
        'CDE Files number:':{
            'pl':'Liczba plików CDE',
            'es':'Número de archivos CDE',
            'ru':'Количество файлов CDE',
            'de':'Anzahl der CDE-Dateien',
            'it':'Numero di file CDE',
            'fr':'Nombre de fichiers CDE',
        },
        'CDE Test finished':{
            'pl':'EDU Test zakończony',
            'es':'Prueba CDE terminada',
            'ru':'Тест CDE завершен',
            'de':'CDE-Test abgeschlossen',
            'it':'Test CDE terminato',
            'fr':'Test CDE terminé',
        },
        'Max CDE subprocesses:':{
            'pl':'Maks. podprocesów CDE:',
            'es':'Máx. subprocesos CDE:',
            'ru':'Макс. подпроцессов CDE:',
            'de':'Max. CDE-Unterprozesse:',
            'it':'Max sottoprocessi CDE:',
            'fr':'Sous-processus CDE max. :',
        },
        'Maximum number of Custom Data Extractor subprocesses\nthat may run at once. This scan dialog overrides\nthe configured default.':{
            'pl':'Maksymalna liczba podprocesów ekstraktora Custom Data\nuruchomionych jednocześnie. Wartość w tym dialogu\nzastępuje ustawienie domyślne.',
            'es':'Número máximo de subprocesos de Custom Data\nejecutados a la vez. Este diálogo de escaneo sustituye\nel valor predeterminado.',
            'ru':'Максимальное число одновременно работающих\nподпроцессов Custom Data. Значение в этом диалоге\nсканирования заменяет значение по умолчанию.',
            'de':'Maximale Anzahl gleichzeitig laufender\nCustom-Data-Unterprozesse. Dieser Scan-Dialog\nüberschreibt den Standardwert.',
            'it':'Numero massimo di sottoprocessi Custom Data\neseguiti contemporaneamente. Questa finestra di scansione\nsostituisce il valore predefinito.',
            'fr':'Nombre maximal de sous-processus Custom Data\nexécutés simultanément. Cette boîte de dialogue de scan\nremplace la valeur par défaut.',
        },
        'CDE Timeout not set':{
            'pl':'Nie ustawiony timeout CDE',
            'es':'Timeout CDE no configurado',
            'ru':'Тайм-аут CDE не установлен',
            'de':'CDE-Timeout nicht gesetzt',
            'it':'Timeout CDE non impostato',
            'fr':'Timeout CDE non défini',
        },
        'CDE Total space:':{
            'pl':'Ilość danych CDE',
            'es':'Espacio total CDE',
            'ru':'Общий объём данных CDE',
            'de':'Gesamtgröße der CDE-Daten:',
            'it':'Spazio totale CDE',
            'fr':'Espace total CDE',
        },
        'Cancel':{
            'pl':'Anuluj',
            'es':'Cancelar',
            'ru':'Отменить',
            'de':'Abbrechen',
            'it':'Annulla',
            'fr':'Annuler',
        },
        'Check repacked record\nDelete original record manually if you want.':{
            'pl':'Sprawdź ponownie spakowany rekord\nJeśli chcesz, usuń ręcznie oryginalny rekord.',
            'es':'Verifica el registro reempaquetado\nElimina el registro original manualmente si lo deseas.',
            'ru':'Проверьте повторно упакованный запись\nУдалите оригинальную запись вручную, если хотите.',
            'de':'Überprüfen Sie das erneut verpackte Protokoll\nLöschen Sie das Originalprotokoll manuell, wenn Sie möchten.',
            'it':'Controlla il record ripacchettato\nElimina manualmente il record originale se lo desideri.',
            'fr':'Vérifiez l’enregistrement reconditionné\nSupprimez l’enregistrement original manuellement si vous le souhaitez.',
        },
        'Checked on the file or folder name.':{
            'pl':'Sprawdzane na nazwie pliku lub folderu.',
            'es':'Verificado en el nombre del archivo o carpeta.',
            'ru':'Проверено по имени файла или папки.',
            'de':'Überprüft anhand des Dateinamens oder Ordners.',
            'it':'Verificato sul nome del file o della cartella.',
            'fr':'Vérifié sur le nom du fichier ou du dossier.',
        },
        'Checking records to load ...':{
            'pl':'Sprawdzanie rekordu do załadowania ...',
            'es':'Comprobando registros para cargar...',
            'ru':'Проверка записей для загрузки...',
            'de':'Prüfe Datensätze zum Laden...',
            'it':'Controllo dei record da caricare...',
            'fr':'Vérification des enregistrements à charger...',
        },
        'Choose "Where Is It?" Report xml files to import':{
            'pl':'Wybierz raport z "Where Is It?" do importowania',
            'es':'Elija los archivos XML del informe "Where Is It?" para importar',
            'ru':'Выберите XML-файлы отчета "Where Is It?" для импорта',
            'de':'Wählen Sie "Where Is It?"-Bericht XML-Dateien zum Importieren',
            'it':'Scegli i file XML del rapporto "Where Is It?" da importare',
            'fr':'Choisissez les fichiers XML du rapport "Where Is It ?" à importer',
        },
        'Choose record files to import':{
            'pl':'Wybierz pliki rekordów do zaimportowania',
            'es':'Elija los archivos de registro para importar',
            'ru':'Выберите файлы записей для импорта',
            'de':'Wählen Sie Aufzeichnungsdateien zum Importieren',
            'it':'Scegli i file di registro da importare',
            'fr':'Choisissez les fichiers de registre à importer',
        },
        'Clear Search Results':{
            'pl':'Wyczyść wyniki wyszukiwania',
            'es':'Borrar resultados de búsqueda',
            'ru':'Очистить результаты поиска',
            'de':'Suchergebnisse löschen',
            'it':'Cancella risultati di ricerca',
            'fr':'Effacer les résultats de recherche',
        },
        'Click to show full record info':{
            'pl':'Kliknij by pokazać informacje o rekordzie',
            'es':'Haz clic para mostrar la información completa del registro',
            'ru':'Щелкните, чтобы показать полную информацию о записи',
            'de':'Klicken Sie, um die vollständigen Aufzeichnungsinformationen anzuzeigen',
            'it':'Clicca per mostrare le informazioni complete del record',
            'fr':'Cliquez pour afficher les informations complètes du registre',
        },
        'Click to unload (free memory) data of selected record\nDouble click to unload data of all records.':{
            'pl':'Kliknij, aby odładować (zwolnić pamięć) dane wybranego rekordu\nKliknij dwukrotnie, aby odładować dane wszystkich rekordów.',
            'es':'Haz clic para descargar (liberar memoria) los datos del registro seleccionado\nHaz doble clic para descargar los datos de todos los registros.',
            'ru':'Щелкните, чтобы выгрузить (освободить память) данные выбранной записи\nДважды щелкните, чтобы выгрузить данные всех записей.',
            'de':'Klicken Sie, um die Daten des ausgewählten Datensatzes zu entladen (Speicher freigeben)\nDoppelklicken Sie, um die Daten aller Datensätze zu entladen.',
            'it':'Fai clic per scaricare (liberare memoria) i dati del record selezionato\nFai doppio clic per scaricare i dati di tutti i record.',
            'fr':'Cliquez pour décharger (libérer de la mémoire) les données de l’enregistrement sélectionné\nDouble-cliquez pour décharger les données de tous les enregistrements.',
        },
        'Close':{
            'pl':'Zamknij',
            'es':'Cerrar',
            'ru':'Закрыть',
            'de':'Schließen',
            'it':'Chiudi',
            'fr':'Fermer',
        },
        'Common record label:':{
            'pl':'Wspólny identyfikator rekordu',
            'es':'Etiqueta de registro común',
            'ru':'Общий ярлык записи',
            'de':'Gemeinsames Datensatzetikett',
            'it':'Etichetta del record comune',
            'fr':'Étiquette d’enregistrement commune',
        },
        'Completed successfully.':{
            'pl':'Zakończony pomyślnie.',
            'es':'Completado con éxito.',
            'ru':'Завершено успешно.',
            'de':'Erfolgreich abgeschlossen.',
            'it':'Completato con successo.',
            'fr':'Terminé avec succès.',
        },
        'Compression (0-22)':{
            'pl':'Kompresja (0-22)',
            'es':'Compresión (0-22)',
            'ru':'Сжатие (0-22)',
            'de':'Kompression (0-22)',
            'it':'Compressione (0-22)',
            'fr':'Compression (0-22)',
        },
        'Compression:':{
            'pl':'Kompresja:',
            'es':'Compresión:',
            'ru':'Сжатие:',
            'de':'Kompression:',
            'it':'Compressione:',
            'fr':'Compression :',
        },
        'Continue without Custom Data Extractor timeout ?':{
            'pl':'Kontynuować bez ustawionego timeoutu CDE ?',
            'es':'¿Continuar sin configurar el tiempo de espera del Extractor de Datos del Usuario?',
            'ru':'Продолжить без установленного тайм-аута CDE?',
            'de':'Ohne CDE-Timeout fortfahren?',
            'it':'Continuare senza impostare il timeout dell\'Estrattore di Dati Utente?',
            'fr':'Continuer sans définir le délai d\'attente de l\'extracteur de données utilisateur?',
        },
        'Copied to clipboard:':{
            'pl':'Skopiowana do schowka:',
            'es':'Copiado al portapapeles:',
            'ru':'Скопировано в буфер обмена:',
            'de':'In Zwischenablage kopiert:',
            'it':'Copiato negli appunti:',
            'fr':'Copié dans le presse-papiers:',
        },
        'Copied to clipboard.':{
            'pl':'Skopiowano do schowka.',
            'es':'Copiado al portapapeles.',
            'ru':'Скопировано в буфер обмена.',
            'de':'In die Zwischenablage kopiert.',
            'it':'Copiato negli appunti.',
            'fr':'Copié dans le presse-papiers.',
        },
        'Copy':{
            'pl':'Kopiuj',
            'es':'Copiar',
            'ru':'Копировать',
            'de':'Kopieren',
            'it':'Copia',
            'fr':'Copier',
        },
        'Copy full path':{
            'pl':'Kopiuj pełną ścieżkę',
            'es':'Copiar ruta completa',
            'ru':'Копировать полный путь',
            'de':'Vollständigen Pfad kopieren',
            'it':'Copia il percorso completo',
            'fr':'Copier le chemin complet',
        },
        'Click to copy full path':{
            'pl': 'Kliknij, aby skopiować pełną ścieżkę',
            'es': 'Haz clic para copiar la ruta completa',
            'ru': 'Нажмите, чтобы скопировать полный путь',
            'de': 'Klicken, um den vollständigen Pfad zu kopieren',
            'it': 'Clicca per copiare il percorso completo',
            'fr': 'Cliquez pour copier le chemin complet',
        },
        'Create new data record':{
            'pl':'Utwórz nowy rekord',
            'es':'Crear nuevo registro de datos',
            'ru':'Создать новую запись данных',
            'de':'Neuen Datensatz erstellen',
            'it':'Crea nuovo record di dati',
            'fr':'Créer un nouvel enregistrement de données',
        },
        'Create new data record in group:':{
            'pl':'Utwórz nowy rekord w grupie:',
            'es':'Crear nuevo registro de datos en grupo:',
            'ru':'Создать новую запись данных в группе:',
            'de':'Neuen Datensatz in der Gruppe erstellen:',
            'it':'Crea un nuovo record di dati nel gruppo:',
            'fr':'Créer un nouvel enregistrement de données dans le groupe :',
        },
        'Group assignment failed':{
            'pl':'Nie udało się przypisać rekordu do grupy',
        },
        'Import group (blank for no group):':{
            'pl':'Grupa importu (puste pole oznacza brak grupy):',
            'es':'Grupo de importación (en blanco para no asignar grupo):',
            'ru':'Группа импорта (пусто — без группы):',
            'de':'Importgruppe (leer lassen für keine Gruppe):',
            'it':'Gruppo di importazione (vuoto per nessun gruppo):',
            'fr':'Groupe d’importation (laisser vide pour aucun groupe):',
        },
        'Choose a group for the imported records. Leave blank for no group.':{
            'pl':'Wybierz grupę dla importowanych rekordów. Pozostaw puste, aby nie przypisywać ich do grupy.',
            'es':'Elige un grupo para los registros importados. Déjalo en blanco para no asignar ningún grupo.',
            'ru':'Выберите группу для импортированных записей. Оставьте поле пустым, чтобы не назначать группу.',
            'de':'Wählen Sie eine Gruppe für die importierten Datensätze. Lassen Sie das Feld leer, wenn keine Gruppe zugewiesen werden soll.',
            'it':'Scegli un gruppo per i record importati. Lascia vuoto per non assegnare alcun gruppo.',
            'fr':'Choisissez un groupe pour les enregistrements importés. Laissez vide pour ne choisir aucun groupe.',
        },
        'Type a group name to create it. Leave blank for no group.':{
            'pl':'Wpisz nazwę grupy, aby ją utworzyć. Pozostaw puste, aby nie przypisywać do grupy.',
            'es':'Escribe un nombre para crear un grupo. Déjalo en blanco para no asignar ningún grupo.',
            'ru':'Введите название, чтобы создать группу. Оставьте поле пустым, чтобы не назначать группу.',
            'de':'Geben Sie einen Namen ein, um eine Gruppe zu erstellen. Lassen Sie das Feld leer, wenn keine Gruppe zugewiesen werden soll.',
            'it':'Inserisci un nome per creare un gruppo. Lascia vuoto per non assegnare alcun gruppo.',
            'fr':'Saisissez un nom pour créer un groupe. Laissez vide pour ne choisir aucun groupe.',
        },
        'Import records':{
            'pl':'Import rekordów',
            'es':'Importar registros',
            'ru':'Импорт записей',
            'de':'Datensätze importieren',
            'it':'Importa record',
            'fr':'Importer des enregistrements',
        },
        'Creating dialog ...':{
            'pl':'Tworzenie dialogu" ... ',
            'es':'Creando el diálogo ...',
            'ru':'Создание диалога ...',
            'de':'Dialog erstellen ...',
            'it':'Creando il dialogo ...',
            'fr':'Création du dialogue ...',
        },
        'Creating new data record (Custom Data Extraction)':{
            'pl':'Tworzenie nowego rekordu danych (Ekstrakcja Danych Użytkownika)',
            'es':'Creando nuevo registro de datos (Extracción de Datos del Usuario)',
            'ru':'Создание новой записи данных (Извлечение пользовательских данных)',
            'de':'Erstellen eines neuen Datensatzes (Benutzerdatenextraktion)',
            'it':'Creazione di un nuovo record di dati (Estrazione dei Dati Utente)',
            'fr':'Création d’un nouvel enregistrement de données (Extraction des Données Utilisateur)',
        },
        'Creating new data record (packing)':{
            'en':'Creating new data record (preparation)',
            'pl':'Tworzenie nowego rekordu danych (przygotowanie)',
            'es':'Creando nuevo registro de datos (preparación)',
            'ru':'Создание новой записи данных (подготовка)',
            'de':'Neuen Datensatz erstellen (Vorbereitung)',
            'it':'Creazione di un nuovo record di dati (preparazione)',
            'fr':'Création d’un nouvel enregistrement de données (préparation)',
        },
        'Creating new data record (compression)':{
            'en':'Creating new data record (compression)',
            'pl':'Tworzenie nowego rekordu danych (kompresowanie)',
            'es':'Creando nuevo registro de datos (compresión)',
            'ru':'Создание новой записи данных (сжатие)',
            'de':'Neuen Datensatz erstellen (Komprimierung)',
            'it':'Creazione di un nuovo record di dati (compressione)',
            'fr':'Création d’un nouvel enregistrement de données (compression)',
        },
        'Building filesystem parent index':{
            'en':'Building filesystem parent index',
            'pl':'Budowanie indeksu katalogów nadrzędnych',
            'es':'Creando el índice de directorios padre del sistema de archivos',
            'ru':'Создание индекса родительских каталогов файловой системы',
            'de':'Elternverzeichnisindex des Dateisystems wird erstellt',
            'it':'Creazione dell’indice delle directory padre del file system',
            'fr':'Création de l’index des dossiers parents du système de fichiers',
        },
        'Merging custom data indexes and filesystem flags':{
            'en':'Merging custom data indexes and filesystem flags',
            'pl':'Scalanie indeksów danych własnych i flag systemu plików',
            'es':'Combinando índices de datos personalizados y atributos del sistema de archivos',
            'ru':'Объединение индексов пользовательских данных и флагов файловой системы',
            'de':'Indizes benutzerdefinierter Daten und Dateisystemmerkmale werden zusammengeführt',
            'it':'Unione degli indici dei dati personalizzati e dei flag del file system',
            'fr':'Fusion des index de données personnalisées et des indicateurs du système de fichiers',
        },
        'Sorting entries by code, size, and time':{
            'en':'Sorting entries by code, size, and time',
            'pl':'Sortowanie wpisów według kodu, rozmiaru i czasu',
            'es':'Ordenando entradas por código, tamaño y fecha',
            'ru':'Сортировка записей по коду, размеру и времени',
            'de':'Einträge werden nach Code, Größe und Zeit sortiert',
            'it':'Ordinamento delle voci per codice, dimensione e data',
            'fr':'Tri des entrées par code, taille et date',
        },
        'Ordering directory entries':{
            'en':'Ordering directory entries',
            'pl':'Ustalanie kolejności wpisów katalogów',
            'es':'Ordenando las entradas de directorio',
            'ru':'Упорядочение записей каталогов',
            'de':'Verzeichniseinträge werden angeordnet',
            'it':'Ordinamento delle voci delle directory',
            'fr':'Ordonnancement des entrées de dossiers',
        },
        'Reindexing filesystem names, codes, sizes, times, and parents':{
            'en':'Reindexing filesystem names, codes, sizes, times, and parents',
            'pl':'Przebudowywanie indeksów nazw, kodów, rozmiarów, czasów i katalogów nadrzędnych',
            'es':'Reindexando nombres, códigos, tamaños, fechas y directorios padre',
            'ru':'Переиндексация имён, кодов, размеров, времени и родительских каталогов',
            'de':'Namen, Codes, Größen, Zeiten und Elternverzeichnisse werden neu indiziert',
            'it':'Reindicizzazione di nomi, codici, dimensioni, date e directory padre',
            'fr':'Réindexation des noms, codes, tailles, dates et dossiers parents',
        },
        'Reindexing custom data references':{
            'en':'Reindexing custom data references',
            'pl':'Przebudowywanie odwołań do danych własnych',
            'es':'Reindexando referencias de datos personalizados',
            'ru':'Переиндексация ссылок на пользовательские данные',
            'de':'Referenzen auf benutzerdefinierte Daten werden neu indiziert',
            'it':'Reindicizzazione dei riferimenti ai dati personalizzati',
            'fr':'Réindexation des références aux données personnalisées',
        },
        'Compressing':{
            'en':'Compressing',
            'pl':'Kompresowanie',
            'es':'Comprimiendo',
            'ru':'Сжатие',
            'de':'Komprimierung von',
            'it':'Compressione di',
            'fr':'Compression de',
        },
        'Serializing':{
            'en':'Serializing',
            'pl':'Serializacja',
            'es':'Serializando',
            'ru':'Сериализация',
            'de':'Serialisierung von',
            'it':'Serializzazione di',
            'fr':'Sérialisation de',
        },
        'Copying':{
            'en':'Copying',
            'pl':'Kopiowanie',
            'es':'Copiando',
            'ru':'Копирование',
            'de':'Kopieren von',
            'it':'Copia di',
            'fr':'Copie de',
        },
        'record names':{
            'en':'record names',
            'pl':'nazw rekordów',
            'es':'nombres de registros',
            'ru':'имён записей',
            'de':'Datensatznamen',
            'it':'nomi dei record',
            'fr':'noms des enregistrements',
        },
        'file types and flags':{
            'en':'file types and flags',
            'pl':'typów plików i flag',
            'es':'tipos y atributos de archivos',
            'ru':'типов файлов и флагов',
            'de':'Dateitypen und Merkmale',
            'it':'tipi di file e flag',
            'fr':'types et attributs de fichiers',
        },
        'file sizes':{
            'en':'file sizes',
            'pl':'rozmiarów plików',
            'es':'tamaños de archivos',
            'ru':'размеров файлов',
            'de':'Dateigrößen',
            'it':'dimensioni dei file',
            'fr':'tailles des fichiers',
        },
        'modification times':{
            'en':'modification times',
            'pl':'czasów modyfikacji',
            'es':'fechas de modificación',
            'ru':'времени изменения',
            'de':'Änderungszeiten',
            'it':'date di modifica',
            'fr':'dates de modification',
        },
        'parent links':{
            'en':'parent links',
            'pl':'powiązań z katalogami nadrzędnymi',
            'es':'enlaces a directorios padre',
            'ru':'связей с родительскими каталогами',
            'de':'Verknüpfungen zu Elternverzeichnissen',
            'it':'collegamenti alle directory padre',
            'fr':'liens vers les dossiers parents',
        },
        'custom data indexes':{
            'en':'custom data indexes',
            'pl':'indeksów danych własnych',
            'es':'índices de datos personalizados',
            'ru':'индексов пользовательских данных',
            'de':'Indizes benutzerdefinierter Daten',
            'it':'indici dei dati personalizzati',
            'fr':'index des données personnalisées',
        },
        'custom data':{
            'en':'custom data',
            'pl':'danych własnych',
            'es':'datos personalizados',
            'ru':'пользовательских данных',
            'de':'benutzerdefinierter Daten',
            'it':'dati personalizzati',
            'fr':'données personnalisées',
        },
        'Creating new data record (scanning)':{
            'pl':'Tworzenie nowego rekordu danych (skanowanie)',
            'es':'Creando nuevo registro de datos (escaneo)',
            'ru':'Создание новой записи данных (сканирование)',
            'de':'Erstellen eines neuen Datensatzes (Scannen)',
            'it':'Creazione di un nuovo record di dati (scansione)',
            'fr':'Création d’un nouvel enregistrement de données (scannage)',
        },
        'Custom Data':{
            'pl':'Dane Użytkownika',
            'es':'Datos del Usuario',
            'ru':'Пользовательские данные',
            'de':'Benutzerdaten',
            'it':'Dati Utente',
            'fr':'Données utilisateur',
        },
        'Imported custom data':{
            'pl':'Zaimportowane dane użytkownika',
            'es':'Datos personalizados importados',
            'ru':'Импортированные пользовательские данные',
            'de':'Importierte benutzerdefinierte Daten',
            'it':'Dati personalizzati importati',
            'fr':'Données personnalisées importées',
        },
        'Source details':{
            'pl':'Szczegóły źródła',
            'es':'Detalles del origen',
            'ru':'Сведения об источнике',
            'de':'Quellendetails',
            'it':'Dettagli della fonte',
            'fr':'Détails de la source',
        },
        'Custom Data source information':{
            'pl':'Informacje o źródle danych użytkownika',
            'es':'Información sobre el origen de los datos personalizados',
            'ru':'Информация об источнике пользовательских данных',
            'de':'Informationen zur Quelle der benutzerdefinierten Daten',
            'it':'Informazioni sulla fonte dei dati personalizzati',
            'fr':'Informations sur la source des données personnalisées',
        },
        'Return code':{
            'pl':'Kod zakończenia',
            'es':'Código de retorno',
            'ru':'Код возврата',
            'de':'Rückgabecode',
            'it':'Codice di ritorno',
            'fr':'Code de retour',
        },
        'Custom Data Extraction ended with error':{
            'pl':'Ekstrakcja Danych Użytkownika zakończona błędem',
            'es':'Extracción de Datos del Usuario finalizada con error',
            'ru':'Извлечение пользовательских данных завершено с ошибкой',
            'de':'Benutzerdatenextraktion mit Fehler beendet',
            'it':'Estrazione dei Dati Utente terminata con errore',
            'fr':'L\'extraction des Données Utilisateur s\'est terminée avec une erreur',
        },
        'Custom Data Extraction was aborted':{
            'pl':'Ekstrakcja Danych Użytkownika została przerwana',
            'es':'Extracción de Datos del Usuario fue abortada',
            'ru':'Извлечение пользовательских данных было прервано',
            'de':'Benutzerdatenextraktion wurde abgebrochen',
            'it':'Estrazione dei Dati Utente interrotta',
            'fr':'L\'extraction des Données Utilisateur a été interrompue',
        },
        'Custom Data Extractors:':{
            'pl':'Ekstraktory Danych Użytkownika:',
            'es':'Extractores de Datos del Usuario:',
            'ru':'Экстракторы пользовательских данных:',
            'de':'Benutzerdatenextraktoren:',
            'it':'Estraitori di Dati Utente:',
            'fr':'Extracteurs de Données Utilisateur :',
        },
        'Custom Data extractor command':{
            'pl':'Kryteria plików %',
            'es':'Comando del extractor de Datos del Usuario',
            'ru':'Команда экстрактора пользовательских данных',
            'de':'Benutzerdatenextraktor-Befehl',
            'it':'Comando estrattore di Dati Utente',
            'fr':'Commande de l\'extracteur de Données Utilisateur',
        },
        'Custom Data is empty':{
            'pl':'Dane Użytkownika są puste',
            'es':'Los Datos del Usuario están vacíos',
            'ru':'Пользовательские данные пусты',
            'de':'Benutzerdaten sind leer',
            'it':'I Dati Utente sono vuoti',
            'fr':'Les Données Utilisateur sont vides',
        },
        'Custom Data of':{
            'pl':'Dane Użytkownika pliku',
            'es':'Datos del Usuario del archivo',
            'ru':'Пользовательские данные файла',
            'de':'Benutzerdaten der Datei',
            'it':'Dati Utente del file',
            'fr':'Données Utilisateur du fichier',
        },
        'Dat Files': {
            'pl': 'Pliki Dat',
            'es': 'Archivos Dat',
            'ru': 'Файлы Dat',
            'de': 'Dat-Dateien',
            'it': 'File Dat',
            'fr': 'Fichiers Dat'
        },
        'Data options': {
            'pl': 'Opcje danych',
            'es': 'Opciones de datos',
            'ru': 'Параметры данных',
            'de': 'Datenoptionen',
            'it': 'Opzioni dei dati',
            'fr': 'Options de données'
        },
        'Delete record ...': {
            'pl': 'Skasuj rekord ...',
            'es': 'Eliminar registro ...',
            'ru': 'Удалить запись ...',
            'de': 'Datensatz löschen ...',
            'it': 'Elimina record ...',
            'fr': 'Supprimer l\'enregistrement ...'
        },
        'Delete selected data record ?': {
            'pl': 'Usunąć wybrany rekord danych ?',
            'es': '¿Eliminar el registro de datos seleccionado?',
            'ru': 'Удалить выбранную запись данных ?',
            'de': 'Ausgewählten Datensatz löschen ?',
            'it': 'Eliminare il record dei dati selezionato?',
            'fr': 'Supprimer le registre de données sélectionné ?'
        },
        'Delete selected group ?': {
            'pl': 'Usuń wybraną grupę',
            'es': '¿Eliminar el grupo seleccionado?',
            'ru': 'Удалить выбранную группу ?',
            'de': 'Ausgewählte Gruppe löschen ?',
            'it': 'Eliminare il gruppo selezionato ?',
            'fr': 'Supprimer le groupe sélectionné ?'
        },
        "Don't cross device boundaries (mount points, bindings etc.) - recommended": {
            'pl': 'Nie przekraczaj granic urządzeń (punktów montowania, powiązań itp.) - zalecane',
            'es': 'No cruces los límites de dispositivo (puntos de montaje, enlaces, etc.) - recomendado',
            'ru': 'Не пересекайте границы устройств (точки монтирования, привязки и т.д.) - рекомендуется',
            'de': 'Überschreiten Sie keine Gerätegrenzen (Mount-Punkte, Bindungen usw.) - empfohlen',
            'it': 'Non attraversare i confini dei dispositivi (punti di montaggio, collegamenti, ecc.) - consigliato',
            'fr': 'Ne franchissez pas les limites des périphériques (points de montage, liaisons, etc.) - recommandé'
        },
        "Don't use this criterion": {
            'pl': 'Nie używaj tego kryterium',
            'es': 'No uses este criterio',
            'ru': 'Не используйте этот критерий',
            'de': 'Verwenden Sie dieses Kriterium nicht',
            'it': 'Non utilizzare questo criterio',
            'fr': 'Ne pas utiliser ce critère'
        },
        'Double click to show Custom Data': {
            'pl': 'Kliknij dwukrotnie, aby wyświetlić Dane Użytkownika',
            'es': 'Haz doble clic para mostrar los Datos del Usuario',
            'ru': 'Дважды щелкните, чтобы показать данные пользователя',
            'de': 'Doppelklicken Sie, um Benutzerdaten anzuzeigen',
            'it': 'Fai doppio clic per mostrare i Dati dell\'utente',
            'fr': 'Double-cliquez pour afficher les Données utilisateur'
        },
        'Double click to show full record info': {
            'pl': 'Kliknij dwukrotnie, aby wyświetlić pełne informacje o rekordzie',
            'es': 'Haz doble clic para mostrar la información completa del registro',
            'ru': 'Дважды щелкните, чтобы показать полную информацию о записи',
            'de': 'Doppelklicken Sie, um vollständige Informationen zum Datensatz anzuzeigen',
            'it': 'Fai doppio clic per visualizzare tutte le informazioni sul record',
            'fr': 'Double-cliquez pour afficher les informations complètes sur l\'enregistrement'
        },
        'EXEC_TOOLTIP': {
            'en': "Binary executable, batch script, or entire command\n(depending on the 'shell' option setting)\nthat will run with the full path to the scanned file.\nThe executable may have a full path, be located in a PATH\nenvironment variable, or be interpreted by the system shell\n\ncheck 'shell' option tooltip.",
            'pl': 'Plik wykonywalny binarny, skrypt wsadowy lub całe polecenie\n(w zależności od ustawienia opcji "shell")\nktóre zostanie uruchomione z pełną ścieżką do skanowanego pliku.\nPlik wykonywalny może mieć pełną ścieżkę lub być w zmiennej\nśrodowiskowej PATH. Może też być interpretowany przez powłokę.\n\nSprawdź podpowiedź opcji "shell".',
            'es': 'Archivo ejecutable binario, script por lotes o comando completo\n(depende de la configuración de la opción "shell")\nque se ejecutará con la ruta completa al archivo escaneado.\nEl ejecutable puede tener una ruta completa o estar en una\nvariable de entorno PATH. También puede interpretarlo el shell.\n\nConsulta la descripción de la opción "shell".',
            'ru': 'Двоичный исполнимый файл, пакетный скрипт или команда\n(в зависимости от настройки опции "shell")\nзапускаемая с полным путем к сканируемому файлу.\nИсполняемый файл может иметь полный путь или находиться\nв переменной PATH. Его также может обработать оболочка.\n\nСм. подсказку для опции "shell".',
            'de': 'Binäre ausführbare Datei, Batch-Skript oder gesamtes Kommando\n(je nach Einstellung der "shell"-Option)\ndas mit dem vollständigen Pfad zur gescannten Datei läuft.\nDie Datei kann einen vollständigen Pfad haben oder in PATH\nliegen. Sie kann auch von der System-Shell interpretiert werden.\n\nSiehe Tooltip zur Option "shell".',
            'it': 'File eseguibile binario, script batch o comando completo\n(a seconda delle impostazioni dell\'opzione "shell")\nche verrà eseguito con il percorso completo del file scansionato.\nL\'eseguibile può avere un percorso completo o trovarsi\nnella variabile PATH. Può anche essere interpretato dalla shell.\n\nConsulta il suggerimento dell\'opzione "shell".',
            'fr': 'Exécutable binaire, script par lot ou commande complète\n(selon le réglage de l\'option « shell »)\nqui sera lancé avec le chemin complet du fichier scanné.\nL\'exécutable peut avoir un chemin complet ou se trouver\ndans PATH. Il peut aussi être interprété par le shell système.\n\nVoir l\'info-bulle de l\'option « shell ».',
        },
        'GLOB_TOOLTIP': {
            'en': "An expression containing wildcard characters\nsuch as '*','?' or character range '[a-c]'.\n\nPlace '*' at the beginning and end of an expression\nunless you want the expression to be found exactly\nat the beginning or end of a path element\n\n",
            'pl': "Wyrażenie zawierające znaki wieloznaczne\nnp. '*', '?' lub zakres znaków '[a-c]'.\n\nUmieść '*' na początku i na końcu wyrażenia\nchyba że chcesz, aby wyrażenie zostało znalezione dokładnie\nna początku lub na końcu elementu ścieżki\n\n",
            'es': "Una expresión que contiene caracteres comodín\ncomo '*', '?' o un rango de caracteres '[a-c]'.\n\nColoque '*' al principio y al final de una expresión\na menos que desee que la expresión se encuentre exactamente\nal principio o al final de un elemento de la ruta\n\n",
            'ru': "Выражение, содержащее подстановочные символы\nтакие как '*', '?' или диапазон символов '[a-c]'.\n\nПоместите '*' в начало и конец выражения,\nесли вы не хотите, чтобы выражение находилось\nточно в начале или конце элемента пути\n\n",
            'de': "Ein Ausdruck mit Platzhaltern\nwie '*', '?' oder einem Zeichenbereich '[a-c]'.\n\nSetzen Sie '*' an den Anfang und das Ende eines Ausdrucks,\nsofern Sie nicht möchten, dass der Ausdruck\nexakt am Anfang oder Ende eines Pfadelements gefunden wird\n\n",
            'it': "Un'espressione contenente caratteri jolly\ncome '*', '?' o un intervallo di caratteri '[a-c]'.\n\nMetti '*' all'inizio e alla fine di un'espressione\na meno che tu non voglia che l'espressione venga trovata\nesattamente all'inizio o alla fine di un elemento del percorso\n\n",
            'fr': "Une expression contenant des caractères génériques\ncomme '*', '?' ou une plage de caractères '[a-c]'.\n\nPlacez '*' au début et à la fin d'une expression\nà moins que vous ne souhaitiez que l'expression soit trouvée\nexactement au début ou à la fin d'un élément de chemin\n\n",
        },
        'Glob expression on Custom Data': {
            'pl': "Wyrażenie 'glob' na Danych Użytkownika",
            'es': "Expresión 'glob' en Datos de Usuario",
            'ru': "Выражение 'glob' для пользовательских данных",
            'de': "'Glob'-Ausdruck für Benutzerdaten",
            'it': "Espressione 'glob' sui Dati Utente",
            'fr': "Expression 'glob' sur les Données Utilisateur",
        },
        'Glob expression on path element': {
            'pl': "Wyrażenie glob na elementach ścieżki",
            'es': "Expresión glob en elementos de ruta",
            'ru': "Выражение glob для элемента пути",
            'de': "Glob-Ausdruck für Pfadelemente",
            'it': "Espressione glob sugli elementi del percorso",
            'fr': "Expression glob sur les éléments de chemin",
        },
        'Group': {
            'pl': "Grupa",
            'es': "Grupo",
            'ru': "Группа",
            'de': "Gruppe",
            'it': "Gruppo",
            'fr': "Groupe",
        },
        'Groups collapsed at startup': {
            'pl': "Zwiń grupy na starcie",
            'es': "Grupos colapsados al inicio",
            'ru': "Группы свёрнуты при запуске",
            'de': "Gruppen beim Start eingeklappt",
            'it': "Gruppi compressi all'avvio",
            'fr': "Groupes réduits au démarrage",
        },
        'Help': {
            'pl': "Pomoc",
            'es': "Ayuda",
            'ru': "Помощь",
            'de': "Hilfe",
            'it': "Aiuto",
            'fr': "Aide",
        },
        'If you abort at this stage,\nCustom Data will be incomplete.': {
            'pl': "Jeżeli przerwiesz na tym etapie,\nDane Użytkownika nie będą kompletne.",
            'es': "Si cancelas en esta etapa,\nlos Datos de Usuario estarán incompletos.",
            'ru': "Если вы прервёте на этом этапе,\nданные пользователя будут неполными.",
            'de': "Wenn Sie an dieser Stelle abbrechen,\nsind die Benutzerdaten unvollständig.",
            'it': "Se annulli in questa fase,\ni Dati Utente saranno incompleti.",
            'fr': "Si vous annulez à ce stade,\nles Données Utilisateur seront incomplètes.",
        },
        'If you abort at this stage,\nData record will not be created.': {
            'pl': "Jeżeli przerwiesz na tym etapie,\nRekord danych nie zostanie utworzony.",
            'es': "Si cancelas en esta etapa,\nel registro de datos no se creará.",
            'ru': "Если вы прервёте на этом этапе,\nзапись данных не будет создана.",
            'de': "Wenn Sie an dieser Stelle abbrechen,\nwird der Datensatz nicht erstellt.",
            'it': "Se annulli in questa fase,\nil record di dati non sarà creato.",
            'fr': "Si vous annulez à ce stade,\nl'enregistrement de données ne sera pas créé.",
        },
        'Import "Where Is It?" xml ...': {
            'pl': 'Importuj xml z "Where Is It?" ...',
            'es': 'Importar xml de "Where Is It?" ...',
            'ru': 'Импортировать xml из "Where Is It?" ...',
            'de': 'Importiere XML aus "Where Is It?" ...',
            'it': 'Importa xml da "Where Is It?" ...',
            'fr': 'Importer xml de "Where Is It?" ...',
        },
        'Import record ...': {
            'pl': "Importuj rekord ...",
            'es': "Importar registro ...",
            'ru': "Импортировать запись ...",
            'de': "Datensatz importieren ...",
            'it': "Importa record ...",
            'fr': "Importer un enregistrement ...",
        },
        'Importing records': {
            'en': 'Importing records',
            'pl': 'Importowanie rekordów',
            'es': 'Importando registros',
            'ru': 'Импорт записей',
            'de': 'Datensätze werden importiert',
            'it': 'Importazione dei record',
            'fr': 'Importation des enregistrements',
        },
        'Checking record format': {
            'en': 'Checking format',
            'pl': 'Sprawdzanie formatu',
            'es': 'Comprobando el formato',
            'ru': 'Проверка формата',
            'de': 'Format wird geprüft',
            'it': 'Controllo del formato',
            'fr': 'Vérification du format',
        },
        'Copying current-format record': {
            'en': 'Copying current-format record',
            'pl': 'Kopiowanie rekordu w obecnym formacie',
            'es': 'Copiando registro en formato actual',
            'ru': 'Копирование записи в текущем формате',
            'de': 'Datensatz im aktuellen Format wird kopiert',
            'it': 'Copia del record nel formato attuale',
            'fr': 'Copie de l’enregistrement au format actuel',
        },
        'Loading record for conversion': {
            'en': 'Loading record for conversion',
            'pl': 'Wczytywanie rekordu do konwersji',
            'es': 'Cargando registro para convertir',
            'ru': 'Загрузка записи для преобразования',
            'de': 'Datensatz zur Umwandlung wird geladen',
            'it': 'Caricamento del record da convertire',
            'fr': 'Chargement de l’enregistrement à convertir',
        },
        'Decompressing filesystem': {
            'en': 'Decompressing filesystem',
            'pl': 'Rozpakowywanie danych systemu plików',
            'es': 'Descomprimiendo el sistema de archivos',
            'ru': 'Распаковка файловой системы',
            'de': 'Dateisystem wird entpackt',
            'it': 'Decompressione del file system',
            'fr': 'Décompression du système de fichiers',
        },
        'Decompressing custom data': {
            'en': 'Decompressing custom data',
            'pl': 'Rozpakowywanie danych niestandardowych',
            'es': 'Descomprimiendo datos personalizados',
            'ru': 'Распаковка пользовательских данных',
            'de': 'Benutzerdaten werden entpackt',
            'it': 'Decompressione dei dati personalizzati',
            'fr': 'Décompression des données personnalisées',
        },
        'Compressing converted record': {
            'en': 'Compressing converted record',
            'pl': 'Kompresowanie przekonwertowanego rekordu',
            'es': 'Comprimiendo el registro convertido',
            'ru': 'Сжатие преобразованной записи',
            'de': 'Umgewandelter Datensatz wird komprimiert',
            'it': 'Compressione del record convertito',
            'fr': 'Compression de l’enregistrement converti',
        },
        'Adding record to repository': {
            'en': 'Adding record to repository',
            'pl': 'Dodawanie rekordu do repozytorium',
            'es': 'Añadiendo registro al repositorio',
            'ru': 'Добавление записи в хранилище',
            'de': 'Datensatz wird zum Repository hinzugefügt',
            'it': 'Aggiunta del record al repository',
            'fr': 'Ajout de l’enregistrement au dépôt',
        },
        'Import completed successfully.': {
            'pl': "Import zakończony pomyślnie.",
            'es': "Importación completada con éxito.",
            'ru': "Импорт успешно завершён.",
            'de': "Import erfolgreich abgeschlossen.",
            'it': "Importazione completata con successo.",
            'fr': "Importation terminée avec succès.",
        },
        'Import failed': {
            'pl': "Import nie powiódł się",
            'es': "La importación falló",
            'ru': "Импорт не удался",
            'de': "Import fehlgeschlagen",
            'it': "Importazione fallita",
            'fr': "Échec de l'importation",
        },
        'Include hidden files / folders in scan': {
            'pl': "Uwzględniaj pliki/foldery ukryte",
            'es': "Incluir archivos/carpetas ocultos en el escaneo",
            'ru': "Включить скрытые файлы/папки в сканирование",
            'de': "Versteckte Dateien/Ordner in den Scan einbeziehen",
            'it': "Includi file/cartelle nascosti nella scansione",
            'fr': "Inclure les fichiers/dossiers cachés dans l'analyse",
        },
        'Information': {
            'pl': "Informacja",
            'es': "Información",
            'ru': "Информация",
            'de': "Information",
            'it': "Informazione",
            'fr': "Information",
        },
        'Internal Label of the record to be created': {
            'pl': "Wewnętrzny identyfikator rekordu do utworzenia",
            'es': "Etiqueta interna del registro a crear",
            'ru': "Внутренний ярлык записи для создания",
            'de': "Interne Bezeichnung des zu erstellenden Datensatzes",
            'it': "Etichetta interna del record da creare",
            'fr': "Étiquette interne de l'enregistrement à créer",
        },
        "Keep 'Custom Data'": {
            'pl': "Zachowaj 'Dane Użytkownika'",
            'es': "Mantener 'Datos de Usuario'",
            'ru': "Сохранить 'Пользовательские данные'",
            'de': "'Benutzerdaten' behalten",
            'it': "Mantieni 'Dati Utente'",
            'fr': "Garder 'Données Utilisateur'",
        },
        'Label:': {
            'pl': "Nazwa:",
            'es': "Etiqueta:",
            'ru': "Метка:",
            'de': "Bezeichnung:",
            'it': "Etichetta:",
            'fr': "Étiquette :",
        },
        'Language:': {
            'pl': "Język:",
            'es': "Idioma:",
            'ru': "Язык:",
            'de': "Sprache:",
            'it': "Lingua:",
            'fr': "Langue :",
        },
        'License': {
            'pl': "Licencja",
            'es': "Licencia",
            'ru': "Лицензия",
            'de': "Lizenz",
            'it': "Licenza",
            'fr': "Licence",
        },
        'Loading errors': {
            'pl': "Błędy ładowania:",
            'es': "Errores de carga:",
            'ru': "Ошибки загрузки:",
            'de': "Ladefehler:",
            'it': "Errori di caricamento:",
            'fr': "Erreurs de chargement :",
        },
        'Older record format': {
            'en': 'Older record formats',
            'pl': 'Starsze formaty rekordów',
            'es': 'Formatos de registro antiguos',
            'ru': 'Старые форматы записей',
            'de': 'Ältere Datensatzformate',
            'it': 'Formati record precedenti',
            'fr': 'Anciens formats d’enregistrement',
        },
        'Older record format repository warning': {
            'en': 'Records in older formats are skipped while the repository loads. This notice appears every time one is found. The best way to add them to the repository is to import them and migrate them to the current format.\n\nImport compression follows the level in Settings. A high level is recommended to reduce record size; higher levels can take longer.',
            'pl': 'Rekordy w starszych formatach są pomijane podczas wczytywania repozytorium. Ten komunikat pojawia się za każdym razem, gdy zostanie znaleziony taki rekord. Najlepiej dodać je do repozytorium przez import i migrację do obecnego formatu.\n\nImport używa poziomu kompresji z Ustawień. Zalecany jest wysoki poziom, aby zmniejszyć rozmiar rekordów; kompresja może potrwać dłużej.',
            'es': 'Los registros en formatos antiguos se omiten al cargar el repositorio. Este aviso aparece cada vez que se encuentra uno. La mejor forma de añadirlos al repositorio es importarlos y migrarlos al formato actual.\n\nLa compresión de importación usa el nivel configurado en Ajustes. Se recomienda un nivel alto para reducir el tamaño; puede tardar más.',
            'ru': 'Записи в старых форматах пропускаются при загрузке хранилища. Это сообщение появляется каждый раз, когда обнаруживается такая запись. Лучше всего добавить их в хранилище, импортировав и перенесев в текущий формат.\n\nПри импорте используется уровень сжатия из настроек. Для уменьшения размера записей рекомендуется высокий уровень; он может работать дольше.',
            'de': 'Datensätze in älteren Formaten werden beim Laden des Repositorys übersprungen. Dieser Hinweis erscheint jedes Mal, wenn ein solcher Datensatz gefunden wird. Am besten fügen Sie sie durch Import und Migration in das aktuelle Format zum Repository hinzu.\n\nBeim Import gilt die in den Einstellungen festgelegte Komprimierungsstufe. Eine hohe Stufe wird empfohlen, um Datensätze zu verkleinern; sie kann länger dauern.',
            'it': 'I record nei formati precedenti vengono ignorati durante il caricamento del repository. Questo avviso appare ogni volta che ne viene trovato uno. Il modo migliore per aggiungerli al repository è importarli e migrarli al formato attuale.\n\nL’importazione usa il livello di compressione configurato nelle Impostazioni. È consigliato un livello alto per ridurre le dimensioni, anche se può richiedere più tempo.',
            'fr': 'Les enregistrements dans un ancien format sont ignorés lors du chargement du dépôt. Cet avis s’affiche chaque fois qu’un tel enregistrement est détecté. Le mieux est de les ajouter au dépôt en les important et en les migrant vers le format actuel.\n\nL’importation utilise le niveau de compression défini dans les paramètres. Un niveau élevé est recommandé pour réduire la taille des enregistrements, au prix d’un traitement plus long.',
        },
        'Additional older records omitted': {
            'en': '…and {count} more.',
            'pl': '…i jeszcze {count}.',
            'es': '…y {count} más.',
            'ru': '…и ещё: {count}.',
            'de': '…und {count} weitere.',
            'it': '…e altri {count}.',
            'fr': '…et {count} autres.',
        },
        'Loading records': {
            'pl': "Ładowanie rekordów:",
            'es': "Cargando registros:",
            'ru': "Загрузка записей:",
            'de': "Lade Datensätze:",
            'it': "Caricamento record:",
            'fr': "Chargement des enregistrements :",
        },
        'Loading records ...': {
            'pl': "Ładowanie rekordów ...",
            'es': "Cargando registros ...",
            'ru': "Загрузка записей ...",
            'de': "Lade Datensätze ...",
            'it': "Caricamento record ...",
            'fr': "Chargement des enregistrements ...",
        },
        'MASK_TOOLTIP': {
            'en': "Glob expressions separated by comma (',')\ne.g.: '*.7z, *.zip, *.gz'\n\nthe given executable will run\nwith every file matching the expression\n(and size criteria if provided)",
            'pl': "Wyrażenia 'glob' rozdzielone przecinkiem (',')\nnp.: '*.7z, *.zip, *.gz'\n\nPodany plik wykonywalny zostanie uruchomiony\nz każdym plikiem pasującym do wyrażenia\n(i kryteriów rozmiaru, jeśli zostały podane)",
            'es': "Expresiones 'glob' separadas por comas (',')\np.ej.: '*.7z, *.zip, *.gz'\n\nEl ejecutable dado se ejecutará\ncon cada archivo que coincida con la expresión\n(y los criterios de tamaño si se proporcionan)",
            'ru': "Выражения 'glob', разделённые запятой (',')\nнапример: '*.7z, *.zip, *.gz'\n\nДанный исполняемый файл будет запущен\nдля каждого файла, соответствующего выражению\n(и критериям размера, если они указаны)",
            'de': "'Glob'-Ausdrücke, getrennt durch Komma (',')\nz. B.: '*.7z, *.zip, *.gz'\n\nDie angegebene ausführbare Datei wird\nfür jede Datei ausgeführt, die dem Ausdruck entspricht\n(und den Größenkriterien, falls angegeben)",
            'it': "Espressioni 'glob' separate da virgole (',')\nEs.: '*.7z, *.zip, *.gz'\n\nIl file eseguibile specificato verrà eseguito\ncon ogni file che corrisponde all'espressione\n(e ai criteri di dimensione, se forniti)",
            'fr': "Expressions 'glob' séparées par des virgules (',')\np. ex. : '*.7z, *.zip, *.gz'\n\nLe fichier exécutable donné sera exécuté\navec chaque fichier correspondant à l'expression\n(et aux critères de taille, si fournis)",
        },
        'Mark to use CD Extractor': {
            'pl': "Zaznacz by użyć CD ekstraktora",
            'es': "Marcar para usar el extractor de CD",
            'ru': "Отметьте для использования CD Extractor",
            'de': "Markieren, um CD-Extractor zu verwenden",
            'it': "Seleziona per utilizzare il CD Extractor",
            'fr': "Marquer pour utiliser l'extracteur de CD",
        },
        'Max modtime': {
            'pl': "Maksymalny czas modyfikacji",
            'es': "Tiempo máximo de modificación",
            'ru': "Максимальное время изменения",
            'de': "Maximale Änderungszeit",
            'it': "Tempo massimo di modifica",
            'fr': "Temps de modification maximum",
        },
        'Max size': {
            'pl': "Maksymalna wielkość",
            'es': "Tamaño máximo",
            'ru': "Максимальный размер",
            'de': "Maximale Größe",
            'it': "Dimensione massima",
            'fr': "Taille maximale",
        },
        'Min modtime': {
            'pl': "Minimalny czas modyfikacji",
            'es': "Tiempo mínimo de modificación",
            'ru': "Минимальное время изменения",
            'de': "Minimale Änderungszeit",
            'it': "Tempo minimo di modifica",
            'fr': "Temps de modification minimum",
        },
        'Min size': {
            'pl': "Minimalna wielkość",
            'es': "Tamaño mínimo",
            'ru': "Минимальный размер",
            'de': "Minimale Größe",
            'it': "Dimensione minima",
            'fr': "Taille minimale",
        },
        'Minimum file size.': {
            'pl': "Minimalna wielkość pliku.",
            'es': "Tamaño mínimo de archivo.",
            'ru': "Минимальный размер файла.",
            'de': "Minimale Dateigröße.",
            'it': "Dimensione minima del file.",
            'fr': "Taille minimale du fichier.",
        },
        'Name': {
            'pl': 'Nazwa',
            'es': 'Nombre',
            'ru': 'Имя',
            'de': 'Name',
            'it': 'Nome',
            'fr': 'Nom',
        },
        'New record ...': {
            'pl': 'Nowy rekord ...',
            'es': 'Nuevo registro ...',
            'ru': 'Новая запись ...',
            'de': 'Neuer eintrag ...',
            'it': 'Nuovo record ...',
            'fr': 'Nouvel enregistrement ...',
        },
        'New alias name for record': {
            'pl': 'Nowy Alias:',
            'es': 'Nuevo alias:',
            'ru': 'Новое имя псевдонима:',
            'de': 'Neuer Aliasname:',
            'it': 'Nuovo alias:',
            'fr': 'Nouveau nom d\'alias:',
        },
        'New group': {
            'pl': 'Nowa grupa',
            'es': 'Nuevo grupo',
            'ru': 'Новая группа',
            'de': 'Neue Gruppe',
            'it': 'Nuovo gruppo',
            'fr': 'Nouveau groupe',
        },
        'New group ...': {
            'pl': 'Nowa grupa ...',
            'es': 'Nuevo grupo ...',
            'ru': 'Новая группа ...',
            'de': 'Neue Gruppe ...',
            'it': 'Nuovo gruppo ...',
            'fr': 'Nouveau groupe ...',
        },
        'New group name:': {
            'pl': 'Nazwa nowej grupy',
            'es': 'Nombre del nuevo grupo:',
            'ru': 'Имя новой группы:',
            'de': 'Name der neuen Gruppe:',
            'it': 'Nome del nuovo gruppo:',
            'fr': 'Nom du nouveau groupe:',
        },
        'No': {
            'pl': 'Nie',
            'es': 'No',
            'ru': 'Нет',
            'de': 'Nein',
            'it': 'No',
            'fr': 'Non',
        },
        'No CD extracted (empty value)': {
            'pl': 'Puste Dane Użytkownika',
            'es': 'Datos de Usuario Vacíos',
            'ru': 'Пустые данные пользователя',
            'de': 'Leere Benutzerdaten',
            'it': 'Dati Utente Vuoti',
            'fr': 'Données Utilisateur Vides',
        },
        'No Custom Data': {
            'pl': 'Brak Danych Użytkownika',
            'es': 'Sin Datos de Usuario',
            'ru': 'Нет данных пользователя',
            'de': 'Keine Benutzerdaten',
            'it': 'Nessun Dato Utente',
            'fr': 'Pas de Données Utilisateur',
        },
        'No Custom data.': {
            'pl': 'Brak Danych Użytkownika',
            'es': 'Sin Datos de Usuario.',
            'ru': 'Нет данных пользователя.',
            'de': 'Keine Benutzerdaten.',
            'it': 'Nessun Dato Utente.',
            'fr': 'Pas de Données Utilisateur.',
        },
        'No files / No folders': {
            'pl': 'Brak plików / Brak folderów',
            'es': 'No hay archivos / No hay carpetas',
            'ru': 'Нет файлов / Нет папок',
            'de': 'Keine Dateien / Keine Ordner',
            'it': 'Nessun file / Nessuna cartella',
            'fr': 'Aucun fichier / Aucun dossier',
        },
        'No files in records.': {
            'pl': 'Brak plików w rekordach',
            'es': 'No hay archivos en los registros.',
            'ru': 'Нет файлов в записях.',
            'de': 'Keine Dateien in den Einträgen.',
            'it': 'Nessun file nei record.',
            'fr': 'Aucun fichier dans les enregistrements.',
        },
        'No paths to scan.': {
            'pl': 'Brak ścieżek do skanowania',
            'es': 'No hay rutas para escanear.',
            'ru': 'Нет путей для сканирования.',
            'de': 'Keine Pfade zum Scannen.',
            'it': 'Nessun percorso da scansionare.',
            'fr': 'Aucun chemin à scanner.',
        },
        'No records.': {
            'pl': 'Brak rekordów',
            'es': 'No hay registros.',
            'ru': 'Нет записей.',
            'de': 'Keine Einträge.',
            'it': 'Nessun record.',
            'fr': 'Aucun enregistrement.',
        },
        'No search results\nClick to open search dialog.': {
            'pl': 'Brak wyników wyszukiwania\nKliknij by otworzyć dialog wyszukiwania.',
            'es': 'Sin resultados de búsqueda\nHaz clic para abrir el cuadro de búsqueda.',
            'ru': 'Нет результатов поиска\nНажмите, чтобы открыть диалог поиска.',
            'de': 'Keine Suchergebnisse\nKlicken Sie, um den Suchdialog zu öffnen.',
            'it': 'Nessun risultato di ricerca\nClicca per aprire il dialogo di ricerca.',
            'fr': 'Aucun résultat de recherche\nCliquez pour ouvrir la boîte de dialogue de recherche.',
        },
        'OPEN_TOOLTIP': {
            'en': 'Choose the executable file to serve as a custom data extractor...',
            'pl': 'Wybierz plik wykonywalny, który będzie służył jako ekstraktor Danych Użytkownika...',
            'es': 'Elija el archivo ejecutable para servir como extractor de Datos de Usuario...',
            'ru': 'Выберите исполняемый файл, который будет служить экстрактором данных пользователя...',
            'de': 'Wählen Sie die ausführbare Datei, die als Benutzerdaten-Extraktor dient...',
            'it': 'Scegli il file eseguibile da utilizzare come estrattore di Dati Utente...',
            'fr': 'Choisissez le fichier exécutable pour servir d\'extracteur de Données Utilisateur...',
        },
        'Opening dialog ...': {
            'pl': 'Otwieranie dialogu ...',
            'es': 'Abriendo diálogo ...',
            'ru': 'Открытие диалога ...',
            'de': 'Dialog wird geöffnet ...',
            'it': 'Apertura del dialogo ...',
            'fr': 'Ouverture de la boîte de dialogue ...',
        },
        'Options': {
            'pl': 'Opcje',
            'es': 'Opciones',
            'ru': 'Параметры',
            'de': 'Optionen',
            'it': 'Opzioni',
            'fr': 'Options',
        },
        'PARS_TOOLTIP': {
            'en': "The program receives the full path of the file to extract.\nAdd any constant parameters here.\nUse '%' where the file path should appear.\nWithout '%', the path is appended as the last parameter.\nExample: const_param % other_const_param",
            'pl': "Program zostanie uruchomiony ze ścieżką do pliku\njako parametrem. Inne stałe parametry wpisz tutaj,\na skanowany plik oznacz znakiem '%'.\nJeśli go zabraknie, plik będzie ostatnim parametrem.\nNp.: const_param % other_const_param",
            'es': "El programa recibirá la ruta completa del archivo\ncomo parámetro. Escribe aquí otros parámetros fijos\ny marca el archivo escaneado con '%'.\nSin '%', el archivo será el último parámetro.\nEj.: const_param % other_const_param",
            'ru': "Программа получит полный путь к файлу\nкак параметр. Другие постоянные параметры укажите\nздесь, а сканируемый файл отметьте знаком '%'.\nБез знака '%', файл будет последним параметром.\nНапример: const_param % other_const_param",
            'de': "Das Programm erhält den vollständigen Dateipfad\nals Parameter. Weitere feste Parameter hier eintragen\nund die gescannte Datei mit '%' markieren.\nOhne '%'-Zeichen wird die Datei zuletzt übergeben.\nZ. B.: const_param % other_const_param",
            'it': "Il programma riceve il percorso completo del file\ncome parametro. Inserisci qui gli altri parametri fissi\ne indica il file scansionato con '%'.\nSenza '%', il file sarà l'ultimo parametro.\nEs.: const_param % other_const_param",
            'fr': "Le programme reçoit le chemin complet du fichier\ncomme paramètre. Indiquez ici les paramètres fixes\net marquez le fichier scanné avec '%'.\nSans '%', le fichier sera transmis en dernier.\nEx. : const_param % other_const_param"
        },
        'Parameters': {
            'pl': 'Parametry',
            'es': 'Parámetros',
            'ru': 'Параметры',
            'de': 'Parameter',
            'it': 'Parametri',
            'fr': 'Paramètres'
        },
        'Parsing WII files ... ': {
            'pl': 'Parsowanie pliku WII',
            'es': 'Analizando archivos WII...',
            'ru': 'Анализ файлов WII...',
            'de': 'WII-Dateien werden analysiert...',
            'it': 'Analisi dei file WII...',
            'fr': 'Analyse des fichiers WII...'
        },
        'Parsing file(s)': {
            'pl': 'Parsowanie pliku/plików',
            'es': 'Analizando archivo(s)',
            'ru': 'Анализ файла(ов)',
            'de': 'Datei(en) werden analysiert',
            'it': 'Analisi del/dei file',
            'fr': 'Analyse du/des fichier(s)'
        },
        'Path does not exist': {
            'pl': 'Ścieżka nie istnieje',
            'es': 'La ruta no existe',
            'ru': 'Путь не существует',
            'de': 'Pfad existiert nicht',
            'it': 'Il percorso non esiste',
            'fr': 'Le chemin n\'existe pas'
        },
        'Path to scan': {
            'pl': 'Ścieżka do skanowania',
            'es': 'Ruta para escanear',
            'ru': 'Путь для сканирования',
            'de': 'Pfad zum Scannen',
            'it': 'Percorso da analizzare',
            'fr': 'Chemin à analyser'
        },
        'Path:': {
            'pl': 'Ścieżka:',
            'es': 'Ruta:',
            'ru': 'Путь:',
            'de': 'Pfad:',
            'it': 'Percorso:',
            'fr': 'Chemin:'
        },
        'Proceed': {
            'pl': 'Kontynuuj',
            'es': 'Continuar',
            'ru': 'Продолжить',
            'de': 'Fortfahren',
            'it': 'Procedere',
            'fr': 'Continuer'
        },
        'Ready': {
            'pl': 'Gotowy',
            'es': 'Listo',
            'ru': 'Готово',
            'de': 'Bereit',
            'it': 'Pronto',
            'fr': 'Prêt'
        },
        'Record Info': {
            'pl': 'Informacje o rekordzie',
            'es': 'Información del registro',
            'ru': 'Информация о записи',
            'de': 'Aufzeichnungsinfo',
            'it': 'Informazioni sul record',
            'fr': 'Informations sur l\'enregistrement'
        },
        'Record Info ...': {
            'pl': 'Informacje o rekordzie ...',
            'es': 'Información del registro...',
            'ru': 'Информация о записи...',
            'de': 'Aufzeichnungsinfo...',
            'it': 'Informazioni sul record...',
            'fr': 'Informations sur l\'enregistrement...'
        },
        'Record Label': {
            'pl': 'Identyfikator Rekordu',
            'es': 'Etiqueta del registro',
            'ru': 'Метка записи',
            'de': 'Aufzeichnungsetikett',
            'it': 'Etichetta del record',
            'fr': 'Étiquette de l\'enregistrement'
        },
        'Records': {
            'pl': 'Rekordy',
            'es': 'Registros',
            'ru': 'Записи',
            'de': 'Aufzeichnungen',
            'it': 'Record',
            'fr': 'Enregistrements'
        },
        'Records in repository  ': {
            'pl': 'Rekordów w repozytorium    ',
            'es': 'Registros en el repositorio',
            'ru': 'Записей в репозитории',
            'de': 'Aufzeichnungen im Repository',
            'it': 'Record nel repository',
            'fr': 'Enregistrements dans le dépôt'
        },
        'Records loading aborted': {
            'pl': 'Ładowanie rekordów przerwane',
            'es': 'Carga de registros abortada',
            'ru': 'Загрузка записей прервана',
            'de': 'Laden der Aufzeichnungen abgebrochen',
            'it': 'Caricamento dei record interrotto',
            'fr': 'Chargement des enregistrements annulé'
        },
        'Records number:': {
            'pl': 'Ilość rekordów:',
            'es': 'Número de registros:',
            'ru': 'Количество записей:',
            'de': 'Anzahl der Aufzeichnungen:',
            'it': 'Numero di record:',
            'fr': 'Nombre d\'enregistrements:'
        },
        'Records space:': {
            'pl': 'Zajętość rekordów:',
            'es': 'Espacio de registros:',
            'ru': 'Место для записей:',
            'de': 'Aufzeichnungsspeicher:',
            'it': 'Spazio dei record:',
            'fr': 'Espace des enregistrements:'
        },
        'Regular expression': {
            'pl': 'Wyrażenie regularne',
            'es': 'Expresión regular',
            'ru': 'Регулярное выражение',
            'de': 'Regulärer Ausdruck',
            'it': 'Espressione regolare',
            'fr': 'Expression régulière'
        },
        'Regular expression on Custom Data': {
            'pl': 'Wyrażenie regularne na Danych Użytkownika',
            'es': 'Expresión regular en Datos del Usuario',
            'ru': 'Регулярное выражение для пользовательских данных',
            'de': 'Regulärer Ausdruck auf Benutzerdaten',
            'it': 'Espressione regolare sui Dati Utente',
            'fr': 'Expression régulière sur les Données Utilisateur'
        },
        'Regular expression on path element': {
            'pl': 'Wyrażenie regularne na elemencie ścieżki',
            'es': 'Expresión regular en elemento de ruta',
            'ru': 'Регулярное выражение для элемента пути',
            'de': 'Regulärer Ausdruck auf Pfadelement',
            'it': 'Espressione regolare su elemento del percorso',
            'fr': 'Expression régulière sur l\'élément de chemin'
        },
        'Remove group ...': {
            'pl': 'Usuń grupę ...',
            'es': 'Eliminar grupo ...',
            'ru': 'Удалить группу ...',
            'de': 'Gruppe entfernen ...',
            'it': 'Rimuovi gruppo ...',
            'fr': 'Supprimer le groupe ...'
        },
        'Remove record from group ...': {
            'pl': 'Usuń rekord z grupy ...',
            'es': 'Eliminar registro del grupo ...',
            'ru': 'Удалить запись из группы ...',
            'de': 'Aufzeichnung aus Gruppe entfernen ...',
            'it': 'Rimuovi record dal gruppo ...',
            'fr': 'Supprimer l\'enregistrement du groupe ...'
        },
        'Rename / Alias name ...': {
            'pl': 'Zmień nazwę / Utwórz alias ...',
            'es': 'Renombrar / Crear alias ...',
            'ru': 'Переименовать / Создать псевдоним ...',
            'de': 'Umbenennen / Alias erstellen ...',
            'it': 'Rinomina / Crea alias ...',
            'fr': 'Renommer / Créer un alias ...'
        },
        'Rename / Repack ...': {
            'pl': 'Zmień nazwę / Przepakuj ...',
            'es': 'Renombrar / Reempaquetar ...',
            'ru': 'Переименовать / Перепаковать ...',
            'de': 'Umbenennen / Neu packen ...',
            'it': 'Rinomina / Reimpacchetta ...',
            'fr': 'Renommer / Réempaqueter ...'
        },
        'Rename / Repack record': {
            'pl': 'Zmień nazwę / Przepakuj',
            'es': 'Renombrar / Reempaquetar registro',
            'ru': 'Переименовать / Перепаковать запись',
            'de': 'Aufzeichnung umbenennen / Neu packen',
            'it': 'Rinomina / Reimpacchetta record',
            'fr': 'Renommer / Réempaqueter l\'enregistrement'
        },
        'Rename failed.': {
            'pl': 'Zmiana nazwy nie powiodła się.',
            'es': 'Error al renombrar.',
            'ru': 'Ошибка переименования.',
            'de': 'Umbenennung fehlgeschlagen.',
            'it': 'Rinomina fallita.',
            'fr': 'Échec du renommage.'
        },
        'Rename group': {
            'pl': 'Zmień nazwę grupy',
            'es': 'Renombrar grupo',
            'ru': 'Переименовать группу',
            'de': 'Gruppe umbenennen',
            'it': 'Rinomina gruppo',
            'fr': 'Renommer le groupe'
        },
        'Repacking failed': {
            'pl': 'Przepakowaniwe nie powiodło się',
            'es': 'Error al reempaquetar',
            'ru': 'Ошибка перепаковки',
            'de': 'Neu packen fehlgeschlagen',
            'it': 'Reimpacchettamento fallito',
            'fr': 'Échec du réempaquetage'
        },
        'Repacking finished.': {
            'pl': 'Przepakowaniwe zakończone.',
            'es': 'Reempaquetado terminado.',
            'ru': 'Перепаковка завершена.',
            'de': 'Neu packen abgeschlossen.',
            'it': 'Reimpacchettamento completato.',
            'fr': 'Réempaquetage terminé.'
        },
        'Restart Librer to gain full access to the recordset.': {
            'pl': 'Uruchom ponownie Librera by uzyskać pełny dostęp do rekordów.',
            'es': 'Reinicie Librer para obtener acceso completo al conjunto de registros.',
            'ru': 'Перезапустите Librer, чтобы получить полный доступ к набору записей.',
            'de': 'Starten Sie Librer neu, um vollen Zugriff auf den Datensatz zu erhalten.',
            'it': 'Riavvia Librer per ottenere pieno accesso al set di record.',
            'fr': 'Redémarrez Librer pour obtenir un accès complet à l\'ensemble des enregistrements.'
        },
        'SHELL_TOOLTIP': {
            'en': 'Execute in the system shell.\n\nWhen enabled\nCommand with parameters will be passed\nto the system shell as single string\nThe use of pipes, redirection etc. is allowed.\nUsing of quotes (") may be necessary. Scanned\nfiles will be automatically enclosed with quotation marks.\nExample:\n{shell_example}\n\nWhen disabled\nAn executable file must be specified,\nthe contents of the parameters field will be\nsplitted and passed as a parameters list.\n\nIn more complicated cases\nit is recommended to prepare a dedicated shell\nscript and use it as a shell command.',
            'pl': 'Wykonaj w powłoce systemowej.\n\nPo włączeniu\nPolecenie z parametrami zostanie przekazane\ndo powłoki systemowej jako pojedynczy ciąg\nDozwolone jest używanie potoków, przekierowań itp.\nMoże być konieczne użycie cudzysłowów ("). Przeskanowane\npliki zostaną automatycznie ujęte w cudzysłowy.\nPrzykład:\n{shell_example}\n\nPo wyłączeniu\nNależy określić plik wykonywalny,\nzawartość pola parametrów zostanie\npodzielona i przekazana jako lista parametrów.\n\nW bardziej skomplikowanych przypadkach\nzaleca się przygotowanie dedykowanego skryptu powłoki i\nużycie go jako polecenia powłoki.',
            'es': 'Ejecutar en el shell del sistema.\n\nCuando esté habilitado\nEl comando con parámetros se pasará\nal shell del sistema como una sola cadena\nSe permite el uso de pipes, redirección, etc.\nEl uso de comillas (") puede ser necesario. Los archivos\nescaneados se encerrarán automáticamente entre comillas.\nEjemplo:\n{shell_example}\n\nCuando esté deshabilitado\nSe debe especificar un archivo ejecutable,\nlos contenidos del campo de parámetros se\nsepararán y se pasarán como una lista de parámetros.\n\nEn casos más complicados\nse recomienda preparar un script de shell dedicado\ny usarlo como comando de shell.',
            'ru': 'Выполнить в системной оболочке.\n\nКогда включено\nКоманда с параметрами будет передана\nв системную оболочку как одна строка.\nДопускается использование конвейеров, перенаправлений и т.д.\nМожет потребоваться использование кавычек ("). Отсканированные\nфайлы будут автоматически заключены в кавычки.\nПример:\n{shell_example}\n\nКогда выключено\nНеобходимо указать исполнимый файл,\nсодержимое поля параметров будет\nразделено и передано как список параметров.\n\nВ более сложных случаях\nрекомендуется подготовить отдельный скрипт оболочки\nи использовать его как команду оболочки.',
            'de': 'Im System-Shell ausführen.\n\nWenn aktiviert\nWird der Befehl mit Parametern\nals einzelner String an die Shell übergeben.\nDie Verwendung von Pipes, Umleitungen usw. ist erlaubt.\nEs kann notwendig sein, Anführungszeichen (") zu verwenden. Gescannte\nDateien werden automatisch in Anführungszeichen gesetzt.\nBeispiel:\n{shell_example}\n\nWenn deaktiviert\nMuss eine ausführbare Datei angegeben werden,\ndie Inhalte des Parameterfeldes werden\ngesplittet und als Parameterliste übergeben.\n\nIn komplizierteren Fällen\nwird empfohlen, ein dediziertes Shell-Skript vorzubereiten\nund es als Shell-Befehl zu verwenden.',
            'it': 'Esegui nella shell di sistema.\n\nQuando abilitato\nIl comando con i parametri verrà passato\nalla shell di sistema come una singola stringa.\nÈ consentito l\'uso di pipe, reindirizzamenti, ecc.\nPotrebbe essere necessario usare virgolette ("). I file\nscansionati verranno automaticamente racchiusi tra virgolette.\nEsempio:\n{shell_example}\n\nQuando disabilitato\nDeve essere specificato un file eseguibile,\nil contenuto del campo parametri verrà\ndiviso e passato come lista di parametri.\n\nNei casi più complicati\nsi consiglia di preparare uno script shell dedicato\ne utilizzarlo come comando shell.',
            'fr': 'Exécuter dans le shell système.\n\nLorsque activé\nLa commande avec paramètres sera passée\nau shell système sous forme d\'une seule chaîne.\nL\'utilisation de tuyaux, redirections, etc. est autorisée.\nL\'utilisation de guillemets (") peut être nécessaire. Les fichiers\nanalysés seront automatiquement entourés de guillemets.\nExemple :\n{shell_example}\n\nLorsque désactivé\nUn fichier exécutable doit être spécifié,\nle contenu du champ paramètres sera\nséparé et passé sous forme de liste de paramètres.\n\nDans des cas plus compliqués\nil est recommandé de préparer un script shell dédié\net de l\'utiliser comme commande shell.'
        },
        'SIZE_TOOLTIP': {
            'en': 'Integer value [in bytes] or integer with unit.\nLeave the value blank to ignore this criterion.\n\nexamples:\n399\n100B\n125kB\n10MB',
            'pl': 'Wartość całkowita [w bajtach] lub liczba całkowita z jednostką.\nPozostaw wartość pustą, aby zignorować to kryterium.\n\nPrzykłady:\n399\n100B\n125kB\n10MB',
            'es': 'Valor entero [en bytes] o valor entero con unidad.\nDeja el valor en blanco para ignorar este criterio.\n\nEjemplos:\n399\n100B\n125kB\n10MB',
            'ru': 'Целое число [в байтах] или целое число с единицей.\nОставьте значение пустым, чтобы игнорировать этот критерий.\n\nПримеры:\n399\n100B\n125kB\n10MB',
            'de': 'Ganzzahlwert [in Bytes] oder Ganzzahl mit Einheit.\nLassen Sie den Wert leer, um dieses Kriterium zu ignorieren.\n\nBeispiele:\n399\n100B\n125kB\n10MB',
            'it': 'Valore intero [in byte] o valore intero con unità.\nLascia il valore vuoto per ignorare questo criterio.\n\nEsempi:\n399\n100B\n125kB\n10MB',
            'fr': 'Valeur entière [en octets] ou valeur entière avec unité.\nLaissez la valeur vide pour ignorer ce critère.\n\nExemples:\n399\n100B\n125kB\n10MB'
        },
        'Save results': {
            'pl': 'Zapisz wyniki',
            'es': 'Guardar resultados',
            'ru': 'Сохранить результаты',
            'de': 'Ergebnisse speichern',
            'it': 'Salva i risultati',
            'fr': 'Sauvegarder les résultats'
        },
        'Scan': {
            'pl': 'Skanuj',
            'es': 'Escanear',
            'ru': 'Сканировать',
            'de': 'Scannen',
            'it': 'Scansiona',
            'fr': 'Scanner'
        },
        'Search': {
            'pl': 'Szukaj',
            'es': 'Buscar',
            'ru': 'Поиск',
            'de': 'Suchen',
            'it': 'Cerca',
            'fr': 'Rechercher'
        },
        'Search aborted.': {
            'pl': 'Wyszukiwanie przerwane.',
            'es': 'Búsqueda abortada.',
            'ru': 'Поиск прерван.',
            'de': 'Suche abgebrochen.',
            'it': 'Ricerca interrotta.',
            'fr': 'Recherche annulée.'
        },
        'Search in': {
            'pl': 'Poszukiwanie w:',
            'es': 'Buscar en:',
            'ru': 'Поиск в:',
            'de': 'Suche in:',
            'it': 'Cerca in:',
            'fr': 'Rechercher dans:'
        },
        'Search in all records': {
            'pl': 'Szukaj we wszystkich rekordach',
            'es': 'Buscar en todos los registros',
            'ru': 'Поиск во всех записях',
            'de': 'In allen Datensätzen suchen',
            'it': 'Cerca in tutti i record',
            'fr': 'Rechercher dans tous les enregistrements'
        },
        'Search progress': {
            'pl': 'Postęp wyszukiwania',
            'es': 'Progreso de búsqueda',
            'ru': 'Прогресс поиска',
            'de': 'Suchfortschritt',
            'it': 'Progresso della ricerca',
            'fr': 'Progrès de la recherche'
        },
        'Searching...': {
            'pl': 'Wyszukiwanie...',
            'es': 'Buscando...',
            'ru': 'Выполняется поиск...',
            'de': 'Suche läuft...',
            'it': 'Ricerca in corso...',
            'fr': 'Recherche en cours...'
        },
        'Building search results...': {
            'pl': 'Tworzenie listy wyników wyszukiwania...',
            'es': 'Creando los resultados de búsqueda...',
            'ru': 'Формирование результатов поиска...',
            'de': 'Suchergebnisse werden erstellt...',
            'it': 'Creazione dei risultati di ricerca...',
            'fr': 'Création des résultats de recherche...'
        },
        'Selecting search result...': {
            'pl': 'Wybieranie wyniku wyszukiwania...',
            'es': 'Seleccionando el resultado de búsqueda...',
            'ru': 'Выбор результата поиска...',
            'de': 'Suchergebnis wird ausgewählt...',
            'it': 'Selezione del risultato di ricerca...',
            'fr': 'Sélection du résultat de recherche...'
        },
        'Locating search result...': {
            'pl': 'Odszukiwanie wyniku wyszukiwania...',
            'es': 'Buscando el resultado de búsqueda...',
            'ru': 'Поиск результата...',
            'de': 'Suchergebnis wird gesucht...',
            'it': 'Ricerca del risultato...',
            'fr': 'Localisation du résultat de recherche...'
        },
        'No results matching search criteria.': {
            'pl': 'Brak wyników pasujących do kryteriów wyszukiwania.',
            'es': 'No hay resultados que coincidan con los criterios de búsqueda.',
            'ru': 'Нет результатов, соответствующих критериям поиска.',
            'de': 'Keine Ergebnisse entsprechen den Suchkriterien.',
            'it': 'Nessun risultato corrisponde ai criteri di ricerca.',
            'fr': 'Aucun résultat ne correspond aux critères de recherche.'
        },
        'Search result is no longer available in the tree.': {
            'pl': 'Wynik wyszukiwania nie jest już dostępny w drzewie.',
            'es': 'El resultado de búsqueda ya no está disponible en el árbol.',
            'ru': 'Результат поиска больше недоступен в дереве.',
            'de': 'Das Suchergebnis ist im Baum nicht mehr verfügbar.',
            'it': 'Il risultato della ricerca non è più disponibile nell’albero.',
            'fr': 'Le résultat de recherche n’est plus disponible dans l’arborescence.'
        },
        'Search range': {
            'pl': 'Zakres przeszukiwania',
            'es': 'Rango de búsqueda',
            'ru': 'Диапазон поиска',
            'de': 'Suchbereich',
            'it': 'Intervallo di ricerca',
            'fr': 'Plage de recherche'
        },
        'Search records': {
            'pl': 'Przeszukaj rekordy',
            'es': 'Buscar registros',
            'ru': 'Искать записи',
            'de': 'Datensätze durchsuchen',
            'it': 'Cerca nei record',
            'fr': 'Rechercher des enregistrements'
        },
        'Search results': {
            'pl': 'Wyniki wyszukiwania',
            'es': 'Resultados de búsqueda',
            'ru': 'Результаты поиска',
            'de': 'Suchergebnisse',
            'it': 'Risultati della ricerca',
            'fr': 'Résultats de la recherche'
        },
        'Select Directory': {
            'pl': 'Wybierz katalog',
            'es': 'Seleccionar directorio',
            'ru': 'Выбрать каталог',
            'de': 'Verzeichnis auswählen',
            'it': 'Seleziona directory',
            'fr': 'Sélectionner le répertoire'
        },
        'Select File': {
            'pl': 'Wybierz plik',
            'es': 'Seleccionar archivo',
            'ru': 'Выбрать файл',
            'de': 'Datei auswählen',
            'it': 'Seleziona file',
            'fr': 'Sélectionner le fichier'
        },
        'Select Next': {
            'pl': 'Wybierz następny',
            'es': 'Seleccionar siguiente',
            'ru': 'Выбрать следующий',
            'de': 'Nächsten auswählen',
            'it': 'Seleziona successivo',
            'fr': 'Sélectionner suivant'
        },
        'Select Prev': {
            'pl': 'Wybierz poprzedni',
            'es': 'Seleccionar anterior',
            'ru': 'Выбрать предыдущий',
            'de': 'Vorheriges auswählen',
            'it': 'Seleziona precedente',
            'fr': 'Sélectionner précédent'
        },
        'Select device to scan.': {
            'pl': 'Wybierz urządzenie do skanowania.',
            'es': 'Seleccionar dispositivo para escanear.',
            'ru': 'Выберите устройство для сканирования.',
            'de': 'Gerät zum Scannen auswählen.',
            'it': 'Seleziona dispositivo da scansionare.',
            'fr': 'Sélectionner un appareil à scanner.'
        },
        'Selected record / group': {
            'pl': 'Wybrany rekord / grupa',
            'es': 'Registro / grupo seleccionado',
            'ru': 'Выбранная запись / группа',
            'de': 'Ausgewählter Datensatz / Gruppe',
            'it': 'Record / gruppo selezionato',
            'fr': 'Enregistrement / groupe sélectionné'
        },
        'Set path to scan.': {
            'pl': 'Ustaw ścieżkę do skanowania.',
            'es': 'Establecer la ruta para escanear.',
            'ru': 'Установить путь для сканирования.',
            'de': 'Pfad zum Scannen festlegen.',
            'it': 'Imposta il percorso da scansionare.',
            'fr': 'Définir le chemin à scanner.'
        },
        'Settings': {
            'pl': 'Ustawienia',
            'es': 'Configuraciones',
            'ru': 'Настройки',
            'de': 'Einstellungen',
            'it': 'Impostazioni',
            'fr': 'Paramètres'
        },
        'Settings ...': {
            'pl': 'Ustawienia',
            'es': 'Configuraciones...',
            'ru': 'Настройки...',
            'de': 'Einstellungen...',
            'it': 'Impostazioni...',
            'fr': 'Paramètres...'
        },
        'Show Custom Data ...': {
            'pl': 'Pokaż Dane Użytkownika ...',
            'es': 'Mostrar Datos del Usuario ...',
            'ru': 'Показать данные пользователя ...',
            'de': 'Benutzerdaten anzeigen ...',
            'it': 'Mostra Dati utente ...',
            'fr': 'Afficher les données utilisateur ...'
        },
        'Show results': {
            'pl': 'Pokaż wyniki',
            'es': 'Mostrar resultados',
            'ru': 'Показать результаты',
            'de': 'Ergebnisse anzeigen',
            'it': 'Mostra risultati',
            'fr': 'Afficher les résultats'
        },
        'Size': {
            'pl': 'Wielkość',
            'es': 'Tamaño',
            'ru': 'Размер',
            'de': 'Größe',
            'it': 'Dimensione',
            'fr': 'Taille'
        },
        'Start scanning.\n\nIf any Custom Data Extractor is enabled it will be executed\nwith every file that meets its criteria (mask & size).': {
            'pl': 'Rozpocznij skanowanie.\n\nJeśli włączony jest dowolny Ekstraktor Danych, zostanie on uruchomiony\nz każdym plikiem spełniającym jego kryteria (maska i rozmiar)',
            'es': 'Iniciar escaneo.\n\nSi algún extractor de datos del usuario está habilitado, se ejecutará\ncon cada archivo que cumpla con sus criterios (máscara y tamaño).',
            'ru': 'Начать сканирование.\n\nЕсли включен любой экстрактор данных пользователя, он будет выполнен\nс каждым файлом, который соответствует его критериям (маска и размер).',
            'de': 'Scannen starten.\n\nWenn ein benutzerdefinierter Datenextraktor aktiviert ist, wird er ausgeführt\nmit jeder Datei, die seinen Kriterien (Maske und Größe) entspricht.',
            'it': 'Avvia scansione.\n\nSe è attivato un estrattore di dati utente, verrà eseguito\ncon ogni file che soddisfa i suoi criteri (maschera e dimensione).',
            'fr': 'Démarrer l\'analyse.\n\nSi un extracteur de données utilisateur est activé, il sera exécuté\navec chaque fichier qui respecte ses critères (masque et taille).'
        },
        'Scanned data size      ': {
            'pl': 'Rozmiar skanowanych danych ',
            'es': 'Tamaño de datos escaneados ',
            'ru': 'Размер просканированных данных ',
            'de': 'Größe der erfassten Daten ',
            'it': 'Dimensione dei dati scansionati ',
            'fr': 'Taille des données analysées '
        },
        'Sum files quantity    ': {
            'pl': 'Sumaryczna ilość plików    ',
            'es': 'Cantidad total de archivos    ',
            'ru': 'Общее количество файлов    ',
            'de': 'Gesamtanzahl der Dateien    ',
            'it': 'Quantità totale di file    ',
            'fr': 'Quantité totale de fichiers    '
        },
        'Symlink': {
            'pl': 'Powiązanie symboliczne',
            'es': 'Enlace simbólico',
            'ru': 'Символическая ссылка',
            'de': 'Symbolischer Link',
            'it': 'Collegamento simbolico',
            'fr': 'Lien symbolique'
        },
        'TEST_TOOLTIP':{
            'en': 'Select a file and test your Custom Data Extractor.\n\n',
            'pl': 'Wybierz plik i przetestuj swój niestandardowy ekstraktor danych.\n\n',
            'es': 'Seleccione un archivo y pruebe su extractor de datos personalizados.\n\n',
            'ru': 'Выберите файл и протестируйте свой извлекатель пользовательских данных.\n\n',
            'de': 'Wählen Sie eine Datei aus und testen Sie Ihren benutzerdefinierten Datenauszug.\n\n',
            'it': 'Seleziona un file e prova il tuo estrattore di dati personalizzati.\n\n',
            'fr': 'Sélectionnez un fichier et testez votre extracteur de données personnalisées.\n\n',
        },
        'TEST_TOOLTIP_COMMOMN':{
            'en': "Before scanning, test your CDE on one manually\nselected file before running it on every match.\nCheck that it returns the expected data\nand has no unwanted side effects.",
            'pl': 'Przed skanowaniem przetestuj CDE na jednym,\nręcznie wybranym pliku. Sprawdź, czy zwraca\noczekiwane dane i nie powoduje niepożądanych\nefektów ubocznych.',
            'es': "Antes de escanear, prueba el CDE con un archivo\nelegido manualmente. Comprueba que devuelve\nlos datos esperados y no causa efectos\nsecundarios no deseados.",
            'ru': "Перед сканированием проверьте CDE на одном\nфайле, выбранном вручную. Убедитесь, что он\nвозвращает нужные данные и не вызывает\nнежелательных побочных эффектов.",
            'de': "Testen Sie das CDE vor dem Scan an einer\nmanuell gewählten Datei. Prüfen Sie, ob es die\nerwarteten Daten liefert und keine unerwünschten\nNebenwirkungen verursacht.",
            'it': "Prima della scansione, prova il CDE su un file\nscelto manualmente. Verifica che restituisca\ni dati previsti e non provochi effetti\ncollaterali indesiderati.",
            'fr': "Avant le scan, testez le CDE sur un fichier\nchoisi manuellement. Vérifiez qu’il renvoie\nles données attendues sans effet secondaire\nindésirable.",
        },
        'TIMEOUT_TOOLTIP':{
            'en': "Time limit in seconds for one CD extraction.\nThe process is stopped when time runs out.\n\n'0' or blank means no time limit.",
            'pl': "Limit czasu w sekundach dla pojedynczej ekstrakcji.\nPo jego przekroczeniu proces zostanie zatrzymany.\n\n'0' lub puste pole oznacza brak limitu.",
            'es': "Límite en segundos para una extracción.\nAl agotarse el tiempo, se detiene el proceso.\n\n'0' o vacío significa sin límite.",
            'ru': "Лимит времени в секундах для одного извлечения.\nПо истечении времени процесс будет остановлен.\n\n'0' или пустое поле — без ограничения.",
            'de': "Zeitlimit in Sekunden für eine Extraktion.\nNach Ablauf wird der Prozess beendet.\n\n'0' oder leer bedeutet kein Zeitlimit.",
            'it': "Limite in secondi per una singola estrazione.\nAlla scadenza, il processo viene terminato.\n\n'0' o vuoto significa nessun limite.",
            'fr': "Limite en secondes pour une extraction.\nÀ l’expiration, le processus est arrêté.\n\n'0' ou vide signifie sans limite.",
        },
        'TIME_TOOLTIP':{
            'en': 'Date and time in the format below.\nLeave the value blank to ignore this criterion.\n\nexamples:\n2023-12-14 22:21:20\n2023-12-14 22:21\n2023-12-14\n2023-12',
            'pl': 'Data i godzina w poniższym formacie.\nPozostaw wartość pustą, aby zignorować to kryterium.\n\nPrzykłady:\n2023-12-14 22:21:20\n2023-12-14 22:21\n2023-12-14\n2023-12',
            'es': 'Fecha y hora en el formato a continuación.\nDeje el valor en blanco para ignorar este criterio.\n\nEjemplos:\n2023-12-14 22:21:20\n2023-12-14 22:21\n2023-12-14\n2023-12',
            'ru': 'Дата и время в формате ниже.\nОставьте значение пустым, чтобы проигнорировать этот критерий.\n\nПримеры:\n2023-12-14 22:21:20\n2023-12-14 22:21\n2023-12-14\n2023-12',
            'de': 'Datum und Uhrzeit im unten stehenden Format.\nLassen Sie den Wert leer, um dieses Kriterium zu ignorieren.\n\nBeispiele:\n2023-12-14 22:21:20\n2023-12-14 22:21\n2023-12-14\n2023-12',
            'it': 'Data e ora nel formato sottostante.\nLascia il valore vuoto per ignorare questo criterio.\n\nEsempi:\n2023-12-14 22:21:20\n2023-12-14 22:21\n2023-12-14\n2023-12',
            'fr': 'Date et heure au format ci-dessous.\nLaissez la valeur vide pour ignorer ce critère.\n\nExemples:\n2023-12-14 22:21:20\n2023-12-14 22:21\n2023-12-14\n2023-12',
        },
        'Test Custom Data Extractor on selected file ?':{
            'pl': 'Przetestować Ekstraktor Danych Użytkownika na wybranym pliku ?',
            'es': '¿Probar el extractor de datos personalizados en el archivo seleccionado?',
            'ru': 'Протестировать извлекатель пользовательских данных на выбранном файле?',
            'de': 'Den benutzerdefinierten Datenauszug auf der ausgewählten Datei testen?',
            'it': 'Testare l\'estrattore di dati personalizzati sul file selezionato?',
            'fr': 'Tester l\'extracteur de données personnalisées sur le fichier sélectionné ?',
        },
        'Testing selected Custom Data Extractor':{
            'pl': 'Testowanie Ekstraktora Danych Użytkownika',
            'es': 'Probando el extractor de datos personalizados seleccionado',
            'ru': 'Тестирование выбранного извлекателя пользовательских данных',
            'de': 'Testen des ausgewählten benutzerdefinierten Datenauszugs',
            'it': 'Test dell\'estrattore di dati personalizzati selezionato',
            'fr': 'Test de l\'extracteur de données personnalisées sélectionné',
        },
        'Text Files':{
            'pl': 'Pliki tekstowe',
            'es': 'Archivos de texto',
            'ru': 'Текстовые файлы',
            'de': 'Textdateien',
            'it': 'File di testo',
            'fr': 'Fichiers texte',
        },
        'Threshold:':{
            'pl': 'Próg:',
            'es': 'Umbral:',
            'ru': 'Порог:',
            'de': 'Schwellenwert:',
            'it': 'Soglia:',
            'fr': 'Seuil :',
        },
        'Time':{
            'pl': 'Czas',
            'es': 'Tiempo',
            'ru': 'Время',
            'de': 'Zeit',
            'it': 'Tempo',
            'fr': 'Temps',
        },
        'Rec size': {
            'pl': 'Rozm. rek.',
            'es': 'Tam. reg.',
            'ru': 'Размер зап.',
            'de': 'Dat.größe',
            'it': 'Dim. rec.',
            'fr': 'Taille rec.',
        },
        'Scan path': {
            'pl': 'Ścieżka skan.',
            'es': 'Ruta escan.',
            'ru': 'Путь скан.',
            'de': 'Scanpfad',
            'it': 'Percorso sc.',
            'fr': 'Chemin scan',
        },
        'CD size': {
            'pl': 'Rozm. CD',
            'es': 'Tam. CD',
            'ru': 'Размер CD',
            'de': 'CD-Größe',
            'it': 'Dim. CD',
            'fr': 'Taille CD',
        },
        'CD refs': {
            'pl': 'Ref. CD',
            'es': 'Refs. CD',
            'ru': 'Ссылки CD',
            'de': 'CD-Refs.',
            'it': 'Rif. CD',
            'fr': 'Réf. CD',
        },
        'FS items': {
            'pl': 'Elem. FS',
            'es': 'Elem. FS',
            'ru': 'Элем. ФС',
            'de': 'FS-Elemente',
            'it': 'Elem. FS',
            'fr': 'Éléments FS',
        },
        'UP_TOOLTIP':{
            'en': 'Use the arrow to change the order\nin which CDE criteria are checked.\n\nIf a file meets several CDE criteria\n(mask & size), the one with higher priority\nwill be executed. In this table, the first\none from the top has the highest priority,\nthe next ones have lower and lower priority.',
            'pl': 'Użyj strzałki, aby zmienić kolejność\nsprawdzania kryteriów CDE.\n\nJeśli plik spełnia kilka kryteriów CDE\n(maska \u200b\u200bi rozmiar), ten o wyższym priorytecie\nzostanie wykonany. W tej tabeli pierwszy\nplik od góry ma najwyższy priorytet,\nkolejne mają coraz niższy priorytet.',
            'es': 'Use la flecha para cambiar el orden\nen el que se verifican los criterios de CDE.\n\nSi un archivo cumple con varios criterios de CDE\n(máscara y tamaño), el de mayor prioridad\nserá ejecutado. En esta tabla, el primero\ndesde arriba tiene la mayor prioridad,\nlos siguientes tienen menor prioridad.',
            'ru': 'Используйте стрелку, чтобы изменить порядок\nпроверки критериев CDE.\n\nЕсли файл соответствует нескольким критериям CDE\n(маска и размер), тот, который имеет более высокий приоритет,\nбудет выполнен. В этой таблице первый\nсверху имеет наивысший приоритет,\nследующие имеют все более низкий приоритет.',
            'de': 'Verwenden Sie den Pfeil, um die Reihenfolge\nzu ändern, in der die CDE-Kriterien überprüft werden.\n\nWenn eine Datei mehrere CDE-Kriterien erfüllt\n(Maske und Größe), wird das mit höherer Priorität\nausgeführt. In dieser Tabelle hat die erste\nvon oben die höchste Priorität,\ndie nächsten haben immer geringere Prioritäten.',
            'it': 'Usa la freccia per cambiare l\'ordine\nin cui i criteri CDE vengono verificati.\n\nSe un file soddisfa più criteri CDE\n(maschera e dimensione), quello con priorità maggiore\nverrà eseguito. In questa tabella, il primo\nin alto ha la priorità più alta,\nquelli successivi hanno priorità sempre minore.',
            'fr': 'Utilisez la flèche pour modifier l\'ordre\nselon lequel les critères CDE sont vérifiés.\n\nSi un fichier satisfait plusieurs critères CDE\n(masque et taille), celui avec la priorité la plus élevée\nsera exécuté. Dans ce tableau, le premier\nen haut a la priorité la plus élevée,\nles suivants ont une priorité de plus en plus basse.',
        },
        'Unload record data':{
            'pl': 'Odładuj dane rekordu',
            'es': 'Descargar datos del registro',
            'ru': 'Загрузить данные записи',
            'de': 'Datensatzdaten entladen',
            'it': 'Scarica i dati del record',
            'fr': 'Décharger les données d\'enregistrement',
        },
        'Unload all records data':{
            'pl': 'Rozładuj wszystkie dane rekordów',
            'es': 'Descargar todos los datos del registro',
            'ru': 'Разгрузить все данные записи',
            'de': 'Alle Datensatzdaten entladen',
            'it': 'Scarica tutti i dati del record',
            'fr': 'Décharger toutes les données d\'enregistrement',
        },
        'Where Is It ? Import Records':{
            'pl': 'Where Is It ? importuj recordy',
            'es': '¿Dónde está? Importar registros',
            'ru': 'Где это? Импортировать записи',
            'de': 'Wo ist es? Datensätze importieren',
            'it': 'Dove si trova? Importa record',
            'fr': 'Où est-ce ? Importer des enregistrements',
        },
        'Where Is It? Import failed':{
            'pl': 'Import z Where Is It? Nie powiódł się',
            'es': '¿Dónde está? La importación falló',
            'ru': 'Где это? Ошибка импорта',
            'de': 'Wo ist es? Import fehlgeschlagen',
            'it': 'Dove si trova? Importazione fallita',
            'fr': 'Où est-ce ? Échec de l\'importation',
        },
        'Wrong executable':{
            'pl': 'Błędny plik wykonywalny',
            'es': 'Ejecutable incorrecto',
            'ru': 'Неверный исполнимый файл',
            'de': 'Falsche ausführbare Datei',
            'it': 'File eseguibile errato',
            'fr': 'Exécutable incorrect',
        },
        'Wrong mask expression':{
            'pl': 'Błędne wyrażenie maski',
            'es': 'Expresión de máscara incorrecta',
            'ru': 'Неверное выражение маски',
            'de': 'Falsche Maskenausdruck',
            'it': 'Espressione della maschera errata',
            'fr': 'Expression de masque incorrecte',
        },
        'XML Files':{
            'pl': 'Pliki XML',
            'es': 'Archivos XML',
            'ru': 'XML файлы',
            'de': 'XML-Dateien',
            'it': 'File XML',
            'fr': 'Fichiers XML',
        },
        'Yes':{
            'pl': 'Tak',
            'es': 'Sí',
            'ru': 'Да',
            'de': 'Ja',
            'it': 'Sì',
            'fr': 'Oui',
        },
        'based on the entire Custom Data of a file.':{
            'pl': 'na podstawie całości Danych Użytkownika pliku.',
            'es': 'basado en los datos completos del usuario de un archivo.',
            'ru': 'на основе всех данных пользователя файла.',
            'de': 'basierend auf den gesamten Benutzerdaten einer Datei.',
            'it': 'basato su tutti i dati utente di un file.',
            'fr': 'basé sur l\'ensemble des données utilisateur d\'un fichier.',
        },
        'based on the file or folder name.':{
            'pl': 'na podstawie nazwy pliku lub folderu.',
            'es': 'basado en el nombre del archivo o carpeta.',
            'ru': 'на основе имени файла или папки.',
            'de': 'basierend auf dem Dateinamen oder Ordnernamen.',
            'it': 'basato sul nome del file o della cartella.',
            'fr': 'basé sur le nom du fichier ou du dossier.',
        },
        'empty expression':{
            'pl': 'wyrażenie błędne',
            'es': 'expresión vacía',
            'ru': 'пустое выражение',
            'de': 'leerer Ausdruck',
            'it': 'espressione vuota',
            'fr': 'expression vide',
        },
        'for path element':{
            'pl': 'dla elementu ścieżki',
            'es': 'para el elemento de la ruta',
            'ru': 'для элемента пути',
            'de': 'für Pfadelement',
            'it': 'per elemento del percorso',
            'fr': 'pour l\'élément de chemin',
        },
        'found':{
            'pl': 'Znaleziono',
            'es': 'Encontrado',
            'ru': 'Найдено',
            'de': 'Gefunden',
            'it': 'Trovato',
            'fr': 'Trouvé',
        },
        'fuzzy expression error':{
            'pl': 'błąd wyrażenia rozmytego',
            'es': 'error de expresión difusa',
            'ru': 'ошибка размытое выражение',
            'de': 'fuzzy Ausdruck Fehler',
            'it': 'errore di espressione fuzzy',
            'fr': 'erreur d\'expression floue',
        },
        'fuzzy threshold error':{
            'pl': 'błąd wartości progu dopasowania rozmytego',
            'es': 'error de umbral difuso',
            'ru': 'ошибка порогового значения для нечеткого совпадения',
            'de': 'fuzzy Schwellenwert Fehler',
            'it': 'errore di soglia fuzzy',
            'fr': 'erreur de seuil flou',
        },
        'glob expression empty':{
            'pl': 'wyrażenie "glob" puste',
            'es': 'expresión glob vacía',
            'ru': 'пустое выражение glob',
            'de': 'glob Ausdruck leer',
            'it': 'espressione glob vuota',
            'fr': 'expression glob vide',
        },
        'group': {
            'pl': 'grupa',
            'es': 'grupo',
            'ru': 'группа',
            'de': 'Gruppe',
            'it': 'gruppo',
            'fr': 'groupe'
        },
        'group:': {
            'pl': 'grupa:',
            'es': 'grupo:',
            'ru': 'группа:',
            'de': 'Gruppe:',
            'it': 'gruppo:',
            'fr': 'groupe:'
        },
        'group: ': {
            'pl': 'grupa: ',
            'es': 'grupo: ',
            'ru': 'группа: ',
            'de': 'Gruppe: ',
            'it': 'gruppo: ',
            'fr': 'groupe: '
        },
        'index of the selected search result / search results total': {
            'pl': 'indeks wybranego wyniku wyszukiwania / całkowita liczba wyników wyszukiwania',
            'es': 'índice del resultado de búsqueda seleccionado / total de resultados de búsqueda',
            'ru': 'индекс выбранного результата поиска / общее количество результатов поиска',
            'de': 'Index des ausgewählten Suchergebnisses / Gesamtzahl der Suchergebnisse',
            'it': 'indice del risultato di ricerca selezionato / totale dei risultati di ricerca',
            'fr': 'indice du résultat de recherche sélectionné / total des résultats de recherche'
        },
        'items': {
            'pl': 'obiektów',
            'es': 'elementos',
            'ru': 'элементов',
            'de': 'Elemente',
            'it': 'elementi',
            'fr': 'éléments'
        },
        'loading Custom Data ...': {
            'pl': 'ładowanie Danych Użytkownika ...',
            'es': 'cargando Datos del Usuario ...',
            'ru': 'загрузка данных пользователя ...',
            'de': 'Benutzerdaten werden geladen ...',
            'it': 'caricamento Dati dell\'Utente ...',
            'fr': 'chargement des Données Utilisateur ...'
        },
        'loading filestructure ...': {
            'pl': 'ładowanie struktury plików ...',
            'es': 'cargando la estructura de archivos ...',
            'ru': 'загрузка структуры файлов ...',
            'de': 'Laden der Dateistruktur ...',
            'it': 'caricamento della struttura dei file ...',
            'fr': 'chargement de la structure des fichiers ...'
        },
        'max size value error': {
            'pl': 'błąd wartości wielkość max',
            'es': 'error en el valor de tamaño máximo',
            'ru': 'ошибка значения максимального размера',
            'de': 'Fehler im Wert für die maximale Größe',
            'it': 'errore nel valore della dimensione massima',
            'fr': 'erreur de valeur de taille maximale'
        },
        'min size value error': {
            'pl': 'błąd wartości wielkość min',
            'es': 'error en el valor de tamaño mínimo',
            'ru': 'ошибка значения минимального размера',
            'de': 'Fehler im Wert für die minimale Größe',
            'it': 'errore nel valore della dimensione minima',
            'fr': 'erreur de valeur de taille minimale'
        },
        'one device mode': {
            'pl': 'tryb pojedynczego urządzenia',
            'es': 'modo de un solo dispositivo',
            'ru': 'режим одного устройства',
            'de': 'Einzelgerätemodus',
            'it': 'modalità dispositivo singolo',
            'fr': 'mode un seul appareil'
        },
        'record:': {
            'pl': 'rekord:',
            'es': 'registro:',
            'ru': 'запись:',
            'de': 'Datensatz:',
            'it': 'record:',
            'fr': 'enregistrement:'
        },
        'regular expression empty': {
            'pl': 'wyrażenie regularne puste',
            'es': 'expresión regular vacía',
            'ru': 'пустое регулярное выражение',
            'de': 'leerer regulärer Ausdruck',
            'it': 'espressione regolare vuota',
            'fr': 'expression régulière vide'
        },
        'regular expression error': {
            'pl': 'błąd wyrażenia regularnego',
            'es': 'error en la expresión regular',
            'ru': 'ошибка регулярного выражения',
            'de': 'Fehler im regulären Ausdruck',
            'it': 'errore nell\'espressione regolare',
            'fr': 'erreur d\'expression régulière'
        },
        'rename': {
            'pl': 'nowa nazwa',
            'es': 'renombrar',
            'ru': 'переименовать',
            'de': 'umbenennen',
            'it': 'rinominare',
            'fr': 'renommer'
        },
        'scan path': {
            'pl': 'ścieżka skanowania',
            'es': 'ruta de escaneo',
            'ru': 'путь сканирования',
            'de': 'Scan-Pfad',
            'it': 'percorso di scansione',
            'fr': 'chemin de numérisation'
        },
        'subpath': {
            'pl': 'podścieżka',
            'es': 'subruta',
            'ru': 'подпуть',
            'de': 'Unterpfad',
            'it': 'sotto-percorso',
            'fr': 'sous-chemin'
        },
        'to group:': {
            'pl': 'do grupy:',
            'es': 'al grupo:',
            'ru': 'в группу:',
            'de': 'zur Gruppe:',
            'it': 'al gruppo:',
            'fr': 'au groupe:'
        },
        'with Error': {
            'pl': 'błędem',
            'es': 'con error',
            'ru': 'с ошибкой',
            'de': 'mit Fehler',
            'it': 'con errore',
            'fr': 'avec erreur'
        },
        'wrong threshold value': {
            'pl': 'błędna wartość progu',
            'es': 'valor de umbral incorrecto',
            'ru': 'неправильное значение порога',
            'de': 'falscher Schwellenwert',
            'it': 'valore di soglia errato',
            'fr': 'valeur de seuil incorrecte'
        },
        'Case sensitive': {
            'pl': 'Uwzględnij wielkość znaków',
            'es': 'Distinguir entre mayúsculas y minúsculas',
            'ru': 'Учитывать регистр',
            'de': 'Groß- und Kleinschreibung beachten',
            'it': 'Rispetta le maiuscole e minuscole',
            'fr': 'Respecter la casse'
        },
        'Checked on the entire Custom Data of a file.': {
            'pl': 'Sprawdzane na Danych Użytkownika pliku.',
            'es': 'Comprobado en los Datos de Usuario de un archivo.',
            'ru': 'Проверено по данным пользователя файла.',
            'de': 'Überprüft auf den Benutzerdefinierten Daten einer Datei.',
            'it': 'Controllato sui Dati Utente di un file.',
            'fr': 'Vérifié sur les Données Utilisateur d’un fichier.'
        },
        'Empty executable nr': {
            'pl': 'Pusty plik wykonywalny nr',
            'es': 'Archivo ejecutable vacío núm.',
            'ru': 'Пустой исполняемый файл №',
            'de': 'Leere ausführbare Datei Nr.',
            'it': 'File eseguibile vuoto n.',
            'fr': 'Fichier exécutable vide n°'
        },
        'Empty mask nr': {
            'pl': 'Pusta ścieżka nr',
            'es': 'Máscara vacía núm.',
            'ru': 'Пустая маска №',
            'de': 'Leere Maske Nr.',
            'it': 'Maschera vuota n.',
            'fr': 'Masque vide n°'
        },
        'Error on CD extraction': {
            'pl': 'Błąd na ekstrakcji Danych Użytkownika',
            'es': 'Error en la extracción de Datos de Usuario',
            'ru': 'Ошибка при извлечении данных пользователя',
            'de': 'Fehler bei der CD-Extraktion',
            'it': 'Errore nell\'estrazione dei Dati Utente',
            'fr': 'Erreur lors de l\'extraction des Données Utilisateur'
        },
        'Executable': {
            'pl': 'Plik wykonywalny',
            'es': 'Archivo ejecutable',
            'ru': 'Исполняемый файл',
            'de': 'Ausführbare Datei',
            'it': 'File eseguibile',
            'fr': 'Fichier exécutable'
        },
        'Executable Files': {
            'pl': 'Pliki Wykonywalne',
            'es': 'Archivos Ejecutables',
            'ru': 'Исполняемые файлы',
            'de': 'Ausführbare Dateien',
            'it': 'File eseguibili',
            'fr': 'Fichiers exécutables'
        },
        'Exit': {
            'pl': 'Zamknij',
            'es': 'Salir',
            'ru': 'Выход',
            'de': 'Beenden',
            'it': 'Esci',
            'fr': 'Quitter'
        },
        'Export': {
            'pl': 'Eksport',
            'es': 'Exportar',
            'ru': 'Экспорт',
            'de': 'Exportieren',
            'it': 'Esporta',
            'fr': 'Exporter'
        },
        'Export failed': {
            'pl': 'Eksport nie powiódł się',
            'es': 'Error en la exportación',
            'ru': 'Ошибка экспорта',
            'de': 'Export fehlgeschlagen',
            'it': 'Esportazione fallita',
            'fr': 'Échec de l\'exportation'
        },
        'Export record ...': {
            'pl': 'Eksportuj rekord',
            'es': 'Exportar registro ...',
            'ru': 'Экспортировать запись ...',
            'de': 'Datensatz exportieren ...',
            'it': 'Esporta record ...',
            'fr': 'Exporter l\'enregistrement ...'
        },
        'Debug save': {
            'pl': 'Debugowy zapis',
            'es': 'Guardar para depuración',
            'ru': 'Отладочное сохранение',
            'de': 'Debug-Speichern',
            'it': 'Salvataggio debug',
            'fr': 'Enregistrement de débogage'
        },
        'Debug save failed': {
            'pl': 'Debugowy zapis nie powiódł się',
            'es': 'Error en el guardado de depuración',
            'ru': 'Ошибка отладочного сохранения',
            'de': 'Debug-Speichern fehlgeschlagen',
            'it': 'Salvataggio di debug non riuscito',
            'fr': 'Échec de l\'enregistrement de débogage'
        },
        'Saving debug record components...': {
            'pl': 'Zapisywanie składowych rekordu (debug)...',
            'es': 'Guardando componentes del registro (depuración)...',
            'ru': 'Сохранение компонентов записи (отладка)...',
            'de': 'Datensatzkomponenten werden gespeichert (Debug)...',
            'it': 'Salvataggio dei componenti del record (debug)...',
            'fr': 'Enregistrement des composants (débogage)...'
        },
        'Extracted Custom Data: ': {
            'pl': 'Wyekstraktowane Dane Użytkownika: ',
            'es': 'Datos de usuario extraídos: ',
            'ru': 'Извлеченные данные пользователя: ',
            'de': 'Extrahierte Benutzerdaten: ',
            'it': 'Dati utente estratti: ',
            'fr': 'Données Utilisateur extraites : '
        },
        'Extraction Errors : ': {
            'pl': 'Błędy Ekstrakcji : ',
            'es': 'Errores de extracción : ',
            'ru': 'Ошибки извлечения : ',
            'de': 'Extraktionsfehler : ',
            'it': 'Errori di estrazione : ',
            'fr': 'Erreurs d\'extraction : '
        },
        'FUZZY_TOOLTIP': {
            'en': 'Fuzzy matching is implemented using SequenceMatcher\nfrom the difflib module. Any file whose similarity\nscore exceeds the threshold will be classified as found.\nThe similarity score is calculated\n',
            'pl': 'Dopasowanie rozmyte jest implementowane przy użyciu SequenceMatcher\nz modułu difflib. Każdy plik, którego podobieństwo\nwynik przekracza próg, zostanie sklasyfikowany jako znaleziony.\nWynik podobieństwa jest obliczany\n',
            'es': 'El emparejamiento difuso se implementa utilizando SequenceMatcher\ndel módulo difflib. Cualquier archivo cuya similitud\npuntuación supere el umbral se clasificará como encontrado.\nLa puntuación de similitud se calcula\n',
            'ru': 'Размытие сопоставления реализуется с использованием SequenceMatcher\nиз модуля difflib. Любой файл, чье сходство\nбалл превышает порог, будет классифицирован как найденный.\nСкорость сходства рассчитывается\n',
            'de': 'Fuzzy-Matching wird mit SequenceMatcher\naus dem difflib-Modul implementiert. Jede Datei, deren Ähnlichkeit\nPunktzahl den Schwellenwert überschreitet, wird als gefunden eingestuft.\nDer Ähnlichkeitswert wird berechnet\n',
            'it': 'Il matching fuzzy è implementato utilizzando SequenceMatcher\ndal modulo difflib. Qualsiasi file la cui similarità\npunteggio supera la soglia verrà classificato come trovato.\nIl punteggio di similarità viene calcolato\n',
            'fr': 'Le rapprochement flou est implémenté en utilisant SequenceMatcher\ndu module difflib. Tout fichier dont le score de similarité\nexcède le seuil sera classé comme trouvé.\nLe score de similarité est calculé\n'
        },
        'File': {
            'pl': 'Plik',
            'es': 'Archivo',
            'ru': 'Файл',
            'de': 'Datei',
            'it': 'File',
            'fr': 'Fichier'
        },
        'File Mask': {
            'pl': 'Maska Plików',
            'es': 'Máscara de archivo',
            'ru': 'Маска файла',
            'de': 'Dateimaske',
            'it': 'Maschera file',
            'fr': 'Masque de fichier'
        },
        'File last modification time': {
            'pl': 'Ostatni czas modyfikacji pliku',
            'es': 'Última hora de modificación del archivo',
            'ru': 'Время последней модификации файла',
            'de': 'Letzte Änderungszeit der Datei',
            'it': 'Ultimo orario di modifica del file',
            'fr': 'Dernière modification du fichier'
        },
        'File size': {
            'pl': 'Wielkość pliku',
            'es': 'Tamaño del archivo',
            'ru': 'Размер файла',
            'de': 'Dateigröße',
            'it': 'Dimensione del file',
            'fr': 'Taille du fichier'
        },
        'Record file': {
            'pl': 'Plik rekordu',
            'es': 'Archivo del registro',
            'ru': 'Файл записи',
            'de': 'Datensatzdatei',
            'it': 'File del record',
            'fr': 'Fichier de l’enregistrement',
        },
        'Compression level': {
            'pl': 'Poziom kompresji',
            'es': 'Nivel de compresión',
            'ru': 'Уровень сжатия',
            'de': 'Komprimierungsstufe',
            'it': 'Livello di compressione',
            'fr': 'Niveau de compression',
        },
        'CDE threads': {
            'pl': 'Wątki CDE',
            'es': 'Hilos CDE',
            'ru': 'Потоки CDE',
            'de': 'CDE-Threads',
            'it': 'Thread CDE',
            'fr': 'Threads CDE',
        },
        'Files with aborted CD extraction': {
            'pl': 'Pliki z błędem podczas ekstrakcji Danych Użytkownika',
            'es': 'Archivos con extracción de Datos de Usuario abortada',
            'ru': 'Файлы с ошибкой при извлечении данных пользователя',
            'de': 'Dateien mit abgebrochener CD-Extraktion',
            'it': 'File con estrazione dei Dati Utente interrotta',
            'fr': 'Fichiers avec extraction des Données Utilisateur interrompue'
        },
        'Files with any correct Custom Data': {
            'pl': 'Pliki z jakimikolwiek poprawnymi Danymi Użytkownika',
            'es': 'Archivos con cualquier dato de usuario correcto',
            'ru': 'Файлы с любыми правильными данными пользователя',
            'de': 'Dateien mit beliebigen korrekten Benutzerdaten',
            'it': 'File con dati utente corretti',
            'fr': 'Fichiers avec des Données Utilisateur correctes'
        },
        'Files with empty CD value': {
            'pl': 'Pliki z pustymi Danymi Użytkownika',
            'es': 'Archivos con datos de usuario vacíos',
            'ru': 'Файлы с пустыми данными пользователя',
            'de': 'Dateien mit leeren Benutzerdaten',
            'it': 'File con dati utente vuoti',
            'fr': 'Fichiers avec des Données Utilisateur vides'
        },
        'Files with error on CD extraction': {
            'pl': 'Pliki z błędem na ekstrakcji Danych Użytkownika',
            'es': 'Archivos con error en la extracción de Datos de Usuario',
            'ru': 'Файлы с ошибкой при извлечении данных пользователя',
            'de': 'Dateien mit Fehler bei der CD-Extraktion',
            'it': 'File con errore nell\'estrazione dei Dati Utente',
            'fr': 'Fichiers avec erreur lors de l\'extraction des Données Utilisateur'
        },
        'Files without Custom Data': {
            'pl': 'Pliki bez Danych Użytkownika',
            'es': 'Archivos sin Datos de Usuario',
            'ru': 'Файлы без данных пользователя',
            'de': 'Dateien ohne Benutzerdaten',
            'it': 'File senza Dati Utente',
            'fr': 'Fichiers sans Données Utilisateur'
        },
        'Search ...': {
            'pl': 'Szukaj ...',
            'es': 'Buscar ...',
            'ru': 'Поиск ...',
            'de': 'Suchen ...',
            'it': 'Cerca ...',
            'fr': 'Rechercher ...'
        },
        'Next search result': {
            'pl': 'Następny wynik wyszukiwania',
            'es': 'Siguiente resultado de búsqueda',
            'ru': 'Следующий результат поиска',
            'de': 'Nächstes Suchergebnis',
            'it': 'Risultato di ricerca successivo',
            'fr': 'Résultat de recherche suivant'
        },
        'Previous search result': {
            'pl': 'Poprzedni wynik wyszukiwania',
            'es': 'Resultado de búsqueda anterior',
            'ru': 'Предыдущий результат поиска',
            'de': 'Vorheriges Suchergebnis',
            'it': 'Risultato di ricerca precedente',
            'fr': 'Résultat de recherche précédent'
        },
        'Show search results': {
            'pl': 'Pokaż wyniki wyszukiwania',
            'es': 'Mostrar resultados de búsqueda',
            'ru': 'Показать результаты поиска',
            'de': 'Suchergebnisse anzeigen',
            'it': 'Mostra i risultati della ricerca',
            'fr': 'Afficher les résultats de recherche'
        },
        "Show 'Size' column in search results": {
            'pl': 'Pokaż kolumnę „Rozmiar” w wynikach wyszukiwania',
            'es': 'Mostrar la columna «Tamaño» en los resultados de búsqueda',
            'ru': 'Показывать столбец «Размер» в результатах поиска',
            'de': 'Die Spalte „Größe“ in den Suchergebnissen anzeigen',
            'it': 'Mostra la colonna «Dimensione» nei risultati di ricerca',
            'fr': 'Afficher la colonne « Taille » dans les résultats de recherche'
        },
        "Show 'Time' column in search results": {
            'pl': 'Pokaż kolumnę „Czas” w wynikach wyszukiwania',
            'es': 'Mostrar la columna «Hora» en los resultados de búsqueda',
            'ru': 'Показывать столбец «Время» в результатах поиска',
            'de': 'Die Spalte „Zeit“ in den Suchergebnissen anzeigen',
            'it': 'Mostra la colonna «Ora» nei risultati di ricerca',
            'fr': 'Afficher la colonne « Heure » dans les résultats de recherche'
        },
        'Next match': {
            'pl': 'Następne dopasowanie',
            'es': 'Coincidencia siguiente',
            'ru': 'Следующее совпадение',
            'de': 'Nächster Treffer',
            'it': 'Corrispondenza successiva',
            'fr': 'Correspondance suivante'
        },
        'Previous match': {
            'pl': 'Poprzednie dopasowanie',
            'es': 'Coincidencia anterior',
            'ru': 'Предыдущее совпадение',
            'de': 'Vorheriger Treffer',
            'it': 'Corrispondenza precedente',
            'fr': 'Correspondance précédente'
        },
        'index of selected text match / total matches': {
            'pl': 'indeks wybranego dopasowania tekstu / liczba dopasowań',
            'es': 'índice de coincidencia de texto seleccionada / coincidencias totales',
            'ru': 'индекс выбранного текстового совпадения / всего совпадений',
            'de': 'Index des ausgewählten Texttreffers / Treffer insgesamt',
            'it': 'indice della corrispondenza di testo selezionata / corrispondenze totali',
            'fr': 'index de la correspondance textuelle sélectionnée / correspondances totales'
        },
        'Found Files': {
            'pl': 'Znaleziono plików',
            'es': 'Archivos encontrados',
            'ru': 'Найдено файлов',
            'de': 'Gefundene Dateien',
            'it': 'File trovati',
            'fr': 'Fichiers trouvés'
        },
        'Full path copied to clipboard': {
            'pl': 'Pełna ścieżka skopiowana do schowka',
            'es': 'Ruta completa copiada al portapapeles',
            'ru': 'Полный путь скопирован в буфер обмена',
            'de': 'Vollständiger Pfad in die Zwischenablage kopiert',
            'it': 'Percorso completo copiato negli appunti',
            'fr': 'Chemin complet copié dans le presse-papiers'
        },
        'Fuzzy match on Custom Data': {
            'pl': 'Dopasowanie rozmyte na Danych Użytkownika',
            'es': 'Coincidencia difusa en los Datos de Usuario',
            'ru': 'Размытие сопоставления на данных пользователя',
            'de': 'Fuzzy-Matching auf Benutzerdaten',
            'it': 'Matching fuzzy sui Dati Utente',
            'fr': 'Correspondance floue sur les Données Utilisateur'
        },
        'Fuzzy match on path element': {
            'pl': 'Dopasowanie rozmyte na elemencie ścieżki',
            'es': 'Coincidencia difusa en el elemento de la ruta',
            'ru': 'Размытие сопоставления на элементе пути',
            'de': 'Fuzzy-Matching auf Pfadelement',
            'it': 'Matching fuzzy su elemento del percorso',
            'fr': 'Correspondance floue sur l\'élément du chemin'
        },
        'Theme': {
            'pl': 'Motyw',
            'es': 'Tema',
            'ru': 'Тема',
            'de': 'Thema',
            'it': 'Tema',
            'fr': 'Thème',
        },
        'Set defaults': {
            'pl': 'Ustaw domyślne',
            'es': 'Establecer valores predeterminados',
            'ru': 'Установить настройки по умолчанию',
            'de': 'Standardwerte festlegen',
            'it': 'Imposta predefiniti',
            'fr': 'Définir les valeurs par défaut',
        },
        "Select first search result after searching": {
            "pl": "Wybierz pierwszy wynik wyszukiwania",
            "es": "Seleccionar el primer resultado de búsqueda",
            "ru": "Выбрать первый результат поиска",
            "de": "Erstes Suchergebnis auswählen",
            "it": "Seleziona il primo risultato della ricerca",
            "fr": "Sélectionner le premier résultat de recherche"
        },
        '% File criteria': {
            'pl': 'Kryteria dla plików (%)',
            'es': 'Criterios de archivo (%)',
            'ru': 'Критерии для файлов (%)',
            'de': 'Dateikriterien (%)',
            'it': 'Criteri per i file (%)',
            'fr': 'Critères des fichiers (%)'
        },
        'Aborted': {
            'pl': 'Przerwano',
            'es': 'Interrumpido',
            'ru': 'Прервано',
            'de': 'Abgebrochen',
            'it': 'Interrotto',
            'fr': 'Interrompu'
        },
        'CSV Files': {
            'pl': 'Pliki CSV',
            'es': 'Archivos CSV',
            'ru': 'Файлы CSV',
            'de': 'CSV-Dateien',
            'it': 'File CSV',
            'fr': 'Fichiers CSV'
        },
        'Cathy Files': {
            'pl': 'Pliki Cathy',
            'es': 'Archivos de Cathy',
            'ru': 'Файлы Cathy',
            'de': 'Cathy-Dateien',
            'it': 'File Cathy',
            'fr': 'Fichiers Cathy'
        },
        'Cathy Import Records': {
            'pl': 'Import rekordów Cathy',
            'es': 'Importar registros de Cathy',
            'ru': 'Импорт записей Cathy',
            'de': 'Cathy-Datensätze importieren',
            'it': 'Importa i record di Cathy',
            'fr': 'Importer les enregistrements Cathy'
        },
        'Cathy Import failed': {
            'pl': 'Import Cathy nie powiódł się',
            'es': 'Error al importar desde Cathy',
            'ru': 'Не удалось импортировать данные Cathy',
            'de': 'Cathy-Import fehlgeschlagen',
            'it': 'Importazione da Cathy non riuscita',
            'fr': 'Échec de l’importation Cathy'
        },
        'Choose "Cathy" data file': {
            'pl': 'Wybierz plik danych „Cathy”',
            'es': 'Seleccione un archivo de datos de «Cathy»',
            'ru': 'Выберите файл данных «Cathy»',
            'de': 'Cathy-Datendatei auswählen',
            'it': 'Seleziona un file dati di «Cathy»',
            'fr': 'Choisir un fichier de données « Cathy »'
        },
        'Choose "VVV" exported data file': {
            'pl': 'Wybierz wyeksportowany plik danych „VVV”',
            'es': 'Seleccione un archivo de datos exportado de «VVV»',
            'ru': 'Выберите экспортированный файл данных «VVV»',
            'de': 'Exportierte VVV-Datendatei auswählen',
            'it': 'Seleziona un file dati esportato da «VVV»',
            'fr': 'Choisir un fichier de données exporté depuis « VVV »'
        },
        'Delete old data record with the same scanned path ?': {
            'pl': 'Usunąć stary rekord danych o tej samej skanowanej ścieżce?',
            'es': '¿Eliminar el registro anterior con la misma ruta escaneada?',
            'ru': 'Удалить старую запись с тем же путем сканирования?',
            'de': 'Alten Datensatz mit demselben Scanpfad löschen?',
            'it': 'Eliminare il vecchio record con lo stesso percorso scansionato?',
            'fr': 'Supprimer l’ancien enregistrement ayant le même chemin analysé ?'
        },
        'Replace records with the same scanned path?': {
            'pl': 'Zastąpić rekordy o tej samej skanowanej ścieżce?',
            'es': '¿Reemplazar los registros con la misma ruta escaneada?',
            'ru': 'Заменить записи с тем же путем сканирования?',
            'de': 'Datensätze mit demselben Scanpfad ersetzen?',
            'it': 'Sostituire i record con lo stesso percorso scansionato?',
            'fr': 'Remplacer les enregistrements ayant le même chemin analysé ?'
        },
        'Existing records with the same scanned path:': {
            'pl': 'Istniejące rekordy o tej samej skanowanej ścieżce:',
            'es': 'Registros existentes con la misma ruta escaneada:',
            'ru': 'Существующие записи с тем же путем сканирования:',
            'de': 'Vorhandene Datensätze mit demselben Scanpfad:',
            'it': 'Record esistenti con lo stesso percorso scansionato:',
            'fr': 'Enregistrements existants ayant le même chemin analysé :'
        },
        'New record:': {
            'pl': 'Nowy rekord:',
            'es': 'Registro nuevo:',
            'ru': 'Новая запись:',
            'de': 'Neuer Datensatz:',
            'it': 'Nuovo record:',
            'fr': 'Nouvel enregistrement :'
        },
        'Replace all matching old records with this new record? This operation cannot be undone.': {
            'pl': 'Zastąpić wszystkie pasujące stare rekordy tym nowym rekordem? Tej operacji nie można cofnąć.',
            'es': '¿Reemplazar todos los registros anteriores coincidentes por este nuevo? Esta operación no se puede deshacer.',
            'ru': 'Заменить все совпадающие старые записи этой новой записью? Это действие нельзя отменить.',
            'de': 'Alle passenden alten Datensätze durch diesen neuen ersetzen? Dieser Vorgang kann nicht rückgängig gemacht werden.',
            'it': 'Sostituire tutti i vecchi record corrispondenti con questo nuovo? Questa operazione non può essere annullata.',
            'fr': 'Remplacer tous les anciens enregistrements correspondants par celui-ci ? Cette opération est irréversible.'
        },
        'More records omitted from this list': {
            'pl': 'Pozostałe rekordy pominięto na liście',
            'es': 'Se omitieron más registros de esta lista',
            'ru': 'Остальные записи не показаны в списке',
            'de': 'Weitere Datensätze werden in dieser Liste ausgelassen',
            'it': 'Altri record omessi da questo elenco',
            'fr': 'Autres enregistrements omis de cette liste'
        },
        'Turn off this prompt globally in Settings': {
            'pl': 'Wyłącz globalnie to pytanie w Ustawieniach',
            'es': 'Desactivar globalmente esta pregunta en Configuración',
            'ru': 'Отключить этот запрос глобально в настройках',
            'de': 'Diese Abfrage global in den Einstellungen deaktivieren',
            'it': 'Disattiva globalmente questa richiesta nelle Impostazioni',
            'fr': 'Désactiver cette demande globalement dans les paramètres'
        },
        'Replace all': {
            'pl': 'Zastąp wszystkie',
            'es': 'Reemplazar todos',
            'ru': 'Заменить все',
            'de': 'Alle ersetzen',
            'it': 'Sostituisci tutti',
            'fr': 'Tout remplacer'
        },
        'Keep all': {
            'pl': 'Zachowaj wszystkie',
            'es': 'Conservar todos',
            'ru': 'Оставить все',
            'de': 'Alle behalten',
            'it': 'Mantieni tutti',
            'fr': 'Tout conserver'
        },
        'Default compression level:': {
            'pl': 'Domyślny poziom kompresji:',
            'es': 'Nivel de compresión predeterminado:',
            'ru': 'Уровень сжатия по умолчанию:',
            'de': 'Standard-Kompressionsstufe:',
            'it': 'Livello di compressione predefinito:',
            'fr': 'Niveau de compression par défaut :'
        },
        'Default maximum subprocesses:': {
            'pl': 'Domyślny limit podprocesów:',
            'es': 'Máximo predeterminado de subprocesos:',
            'ru': 'Лимит подпроцессов по умолчанию:',
            'de': 'Standardlimit für Unterprozesse:',
            'it': 'Limite predefinito dei sottoprocessi:',
            'fr': 'Limite par défaut des sous-processus :'
        },
        'Limits simultaneous subprocesses in search.\nSets the default for Custom Data extraction.\nThe scan dialog can override this value.': {
            'pl': 'Ogranicza jednoczesne podprocesy wyszukiwania.\nUstawia domyślny limit ekstrakcji Custom Data.\nMożna go zmienić w dialogu skanowania.',
            'es': 'Limita los subprocesos simultáneos de búsqueda.\nDefine el límite predeterminado para extraer Custom Data.\nSe puede cambiar en el diálogo de escaneo.',
            'ru': 'Ограничивает число подпроцессов поиска.\nЗадаёт значение по умолчанию для Custom Data.\nЕго можно изменить в диалоге сканирования.',
            'de': 'Begrenzt gleichzeitige Suchunterprozesse.\nLegt den Standard für die Custom-Data-Extraktion fest.\nIm Scan-Dialog kann der Wert geändert werden.',
            'it': 'Limita i sottoprocessi simultanei di ricerca.\nImposta il valore predefinito per Custom Data.\nPuò essere modificato nella finestra di scansione.',
            'fr': 'Limite les sous-processus de recherche simultanés.\nDéfinit la valeur par défaut pour Custom Data.\nElle peut être modifiée dans la fenêtre de scan.'
        },
        'Data compression': {
            'pl': 'Kompresja danych',
            'es': 'Compresión de datos',
            'ru': 'Сжатие данных',
            'de': 'Datenkomprimierung',
            'it': 'Compressione dei dati',
            'fr': 'Compression des données'
        },
        'Parallel processing': {
            'pl': 'Przetwarzanie równoległe',
            'es': 'Procesamiento paralelo',
            'ru': 'Параллельная обработка',
            'de': 'Parallele Verarbeitung',
            'it': 'Elaborazione parallela',
            'fr': 'Traitement parallèle'
        },
        'Choose the language used by the interface.': {
            'pl': 'Wybierz język interfejsu.',
            'es': 'Elige el idioma de la interfaz.',
            'ru': 'Выберите язык интерфейса.',
            'de': 'Wählen Sie die Sprache der Oberfläche.',
            'it': 'Scegli la lingua dell’interfaccia.',
            'fr': 'Choisissez la langue de l’interface.'
        },
        'Preview the selected theme immediately.': {
            'pl': 'Podgląd wybranego motywu pojawia się od razu.',
            'es': 'El tema seleccionado se muestra de inmediato.',
            'ru': 'Выбранная тема применяется сразу для предпросмотра.',
            'de': 'Das gewählte Design wird sofort angezeigt.',
            'it': 'Il tema selezionato viene mostrato subito.',
            'fr': 'Le thème sélectionné s’affiche immédiatement.'
        },
        'Show help text when hovering over controls.': {
            'pl': 'Pokazuj objaśnienia po wskazaniu kontrolek.',
            'es': 'Muestra ayuda al pasar el cursor sobre los controles.',
            'ru': 'Показывать пояснения при наведении на элементы.',
            'de': 'Hilfetexte beim Zeigen auf Bedienelemente anzeigen.',
            'it': 'Mostra aiuto passando il cursore sui controlli.',
            'fr': 'Afficher l’aide au survol des commandes.'
        },
        'Show extra information in tooltips\nwhen hovering over records and status fields.': {
            'pl': 'Pokazuj dodatkowe informacje po wskazaniu rekordów\ni pól statusu.',
            'es': 'Muestra información adicional al pasar el cursor\nsobre registros y campos de estado.',
            'ru': 'Показывать дополнительные сведения при наведении\nна записи и поля состояния.',
            'de': 'Zusatzinformationen beim Zeigen auf Datensätze\nund Statusfelder anzeigen.',
            'it': 'Mostra informazioni aggiuntive passando il cursore\nsui record e sui campi di stato.',
            'fr': 'Afficher des informations supplémentaires au survol\ndes enregistrements et des champs d’état.'
        },
        'Collapse grouped records when the application starts.': {
            'pl': 'Zwijaj grupy rekordów po uruchomieniu aplikacji.',
            'es': 'Contrae los grupos al iniciar la aplicación.',
            'ru': 'Сворачивать группы записей при запуске приложения.',
            'de': 'Gruppen beim Start der Anwendung einklappen.',
            'it': 'Comprimi i gruppi all’avvio dell’applicazione.',
            'fr': 'Réduire les groupes au démarrage de l’application.'
        },
        'Show or hide the modified-time column\nin the record list.': {
            'pl': 'Pokaż lub ukryj kolumnę czasu modyfikacji\nna liście rekordów.',
            'es': 'Muestra u oculta la columna de modificación\nen la lista de registros.',
            'ru': 'Показывать или скрывать столбец времени изменения\nв списке записей.',
            'de': 'Die Spalte mit Änderungszeiten in der Datensatzliste\nanzeigen oder ausblenden.',
            'it': 'Mostra o nascondi la colonna della data di modifica\nnell’elenco dei record.',
            'fr': 'Afficher ou masquer la colonne de modification\ndans la liste des enregistrements.'
        },
        'Show or hide the total size of files found during scanning.': {
            'pl': 'Pokaż lub ukryj łączny rozmiar plików znalezionych podczas skanowania.',
            'es': 'Muestra u oculta el tamaño total de los archivos encontrados durante el escaneo.',
            'ru': 'Показать или скрыть общий размер файлов, найденных при сканировании.',
            'de': 'Die Gesamtgröße der beim Scannen gefundenen Dateien ein- oder ausblenden.',
            'it': 'Mostra o nascondi la dimensione totale dei file trovati durante la scansione.',
            'fr': 'Afficher ou masquer la taille totale des fichiers trouvés lors de l’analyse.'
        },
        'Show or hide the free-space column\nin the record list.': {
            'pl': 'Pokaż lub ukryj kolumnę wolnego miejsca\nna liście rekordów.',
            'es': 'Muestra u oculta la columna de espacio libre\nen la lista de registros.',
            'ru': 'Показывать или скрывать столбец свободного места\nв списке записей.',
            'de': 'Die Spalte für freien Speicherplatz in der Datensatzliste\nanzeigen oder ausblenden.',
            'it': 'Mostra o nascondi la colonna dello spazio libero\nnell’elenco dei record.',
            'fr': 'Afficher ou masquer la colonne d’espace libre\ndans la liste des enregistrements.'
        },
        'Show or hide the size column in the search results window.': {
            'pl': 'Pokaż lub ukryj kolumnę rozmiaru w oknie wyników wyszukiwania.',
            'es': 'Mostrar u ocultar la columna de tamaño en la ventana de resultados de búsqueda.',
            'ru': 'Показывать или скрывать столбец размера в окне результатов поиска.',
            'de': 'Die Spalte für die Größe im Suchergebnisfenster ein- oder ausblenden.',
            'it': 'Mostra o nascondi la colonna della dimensione nella finestra dei risultati della ricerca.',
            'fr': 'Afficher ou masquer la colonne de taille dans la fenêtre des résultats de recherche.'
        },
        'Show or hide the time column in the search results window.': {
            'pl': 'Pokaż lub ukryj kolumnę czasu modyfikacji w oknie wyników wyszukiwania.',
            'es': 'Mostrar u ocultar la columna de hora en la ventana de resultados de búsqueda.',
            'ru': 'Показывать или скрывать столбец времени в окне результатов поиска.',
            'de': 'Die Zeitspalte im Suchergebnisfenster ein- oder ausblenden.',
            'it': 'Mostra o nascondi la colonna dell’ora nella finestra dei risultati della ricerca.',
            'fr': 'Afficher ou masquer la colonne de l’heure dans la fenêtre des résultats de recherche.'
        },
        'Default compression for new records from scans and imports.\nHigher levels make records smaller, but take longer to save.': {
            'pl': 'Domyślna kompresja nowych rekordów ze skanowania\ni importu. Wyższy poziom zmniejsza pliki, ale\nwydłuża ich zapisywanie.',
            'es': 'Compresión predeterminada de registros nuevos\ncreados al escanear o importar. Un nivel mayor reduce\nel tamaño, pero tarda más en guardar.',
            'ru': 'Сжатие по умолчанию для новых записей при\nсканировании и импорте. Высокий уровень уменьшает\nразмер, но увеличивает время сохранения.',
            'de': 'Standardkomprimierung für neue Datensätze aus\nScans und Importen. Höhere Werte verkleinern Dateien,\nbenötigen beim Speichern aber mehr Zeit.',
            'it': 'Compressione predefinita dei nuovi record creati\ncon scansioni e importazioni. Un livello più alto riduce\nla dimensione, ma allunga il salvataggio.',
            'fr': 'Compression par défaut des nouveaux enregistrements\ncréés par scan ou import. Un niveau élevé réduit leur\ntaille, mais allonge l’enregistrement.'
        },
        'Compression level for this new record.\nHigher values reduce file size but take longer.\nConfigured default:': {
            'pl': 'Poziom kompresji nowego rekordu.\nWyższy poziom zmniejsza plik, ale wydłuża zapis.\nUstawienie domyślne:',
            'es': 'Nivel de compresión de este registro.\nUn nivel mayor reduce el tamaño, pero tarda más.\nValor predeterminado:',
            'ru': 'Уровень сжатия новой записи.\nВысокий уровень уменьшает размер, но замедляет запись.\nЗначение по умолчанию:',
            'de': 'Komprimierungsstufe für diesen Datensatz.\nHöhere Werte verkleinern Dateien, brauchen aber länger.\nStandardwert:',
            'it': 'Livello di compressione per questo record.\nUn livello maggiore riduce le dimensioni, ma richiede tempo.\nValore predefinito:',
            'fr': 'Niveau de compression de cet enregistrement.\nUn niveau élevé réduit la taille, mais prend plus de temps.\nValeur par défaut:'
        },
        'Compression level for this import.\nHigher values reduce file size but take longer.': {
            'pl': 'Poziom kompresji importowanych rekordów.\nWyższy poziom zmniejsza pliki, ale wydłuża zapis.',
            'es': 'Nivel de compresión de los registros importados.\nUn nivel mayor reduce el tamaño, pero tarda más.',
            'ru': 'Уровень сжатия импортируемых записей.\nВысокий уровень уменьшает размер, но замедляет запись.',
            'de': 'Komprimierungsstufe für importierte Datensätze.\nHöhere Werte verkleinern Dateien, brauchen aber länger.',
            'it': 'Livello di compressione dei record importati.\nUn livello maggiore riduce le dimensioni, ma richiede tempo.',
            'fr': 'Niveau de compression des enregistrements importés.\nUn niveau élevé réduit la taille, mais prend plus de temps.'
        },
        'Compression level for the repacked record.\nHigher values reduce file size but take longer.': {
            'pl': 'Poziom kompresji przepakowywanego rekordu.\nWyższy poziom zmniejsza plik, ale wydłuża zapis.',
            'es': 'Nivel de compresión del registro reempaquetado.\nUn nivel mayor reduce el tamaño, pero tarda más.',
            'ru': 'Уровень сжатия перепаковываемой записи.\nВысокий уровень уменьшает размер, но замедляет запись.',
            'de': 'Komprimierungsstufe für den neu gepackten Datensatz.\nHöhere Werte verkleinern Dateien, brauchen aber länger.',
            'it': 'Livello di compressione del record riconfezionato.\nUn livello maggiore riduce le dimensioni, ma richiede tempo.',
            'fr': 'Niveau de compression de l’enregistrement recompressé.\nUn niveau élevé réduit la taille, mais prend plus de temps.'
        },
        'Keep Custom Data when repacking the record.': {
            'pl': 'Zachowaj Custom Data podczas przepakowywania rekordu.',
            'es': 'Conserva los datos personalizados al reempaquetar el registro.',
            'ru': 'Сохранить пользовательские данные при перепаковке записи.',
            'de': 'Benutzerdefinierte Daten beim Neupacken beibehalten.',
            'it': 'Mantieni i Custom Data quando riconfezioni il record.',
            'fr': 'Conserver les données personnalisées lors du recompressage.'
        },
        'Create a separate record for every disk.\nThis can create many records.': {
            'pl': 'Utwórz osobny rekord dla każdego dysku.\nMoże to utworzyć wiele rekordów.',
            'es': 'Crea un registro separado por disco.\nEsto puede generar muchos registros.',
            'ru': 'Создавать отдельную запись для каждого диска.\nТак может появиться много записей.',
            'de': 'Für jeden Datenträger einen eigenen Datensatz erstellen.\nDadurch können viele Datensätze entstehen.',
            'it': 'Crea un record separato per ogni disco.\nPotrebbero essere creati molti record.',
            'fr': 'Créer un enregistrement par disque.\nCela peut en créer un grand nombre.'
        },
        'Include hidden files and folders when scanning.': {
            'pl': 'Uwzględniaj ukryte pliki i foldery podczas skanowania.',
            'es': 'Incluye archivos y carpetas ocultos al escanear.',
            'ru': 'Включать скрытые файлы и папки при сканировании.',
            'de': 'Versteckte Dateien und Ordner beim Scannen einbeziehen.',
            'it': 'Includi file e cartelle nascosti durante la scansione.',
            'fr': 'Inclure les fichiers et dossiers cachés lors du scan.'
        },
        'Exclude files or folders matching these patterns\nfrom scans.': {
            'pl': 'Pomijaj podczas skanowania pliki i foldery\npasujące do tych wzorców.',
            'es': 'Excluye del escaneo los archivos y carpetas\nque coincidan con estos patrones.',
            'ru': 'Исключать при сканировании файлы и папки,\nсоответствующие этим шаблонам.',
            'de': 'Dateien und Ordner, die diesen Mustern entsprechen,\nbeim Scannen ausschließen.',
            'it': 'Escludi dalle scansioni file e cartelle\nche corrispondono a questi modelli.',
            'fr': 'Exclure des scans les fichiers et dossiers\ncorrespondant à ces motifs.'
        },
        'Ask before replacing records that already use\nthis scan path.': {
            'pl': 'Pytaj przed zastąpieniem rekordów, które mają\ntę samą ścieżkę skanowania.',
            'es': 'Pregunta antes de reemplazar registros que ya usan\nla misma ruta de escaneo.',
            'ru': 'Спрашивать перед заменой записей с тем же\nпутём сканирования.',
            'de': 'Vor dem Ersetzen von Datensätzen mit demselben\nScanpfad nachfragen.',
            'it': 'Chiedi prima di sostituire i record che usano\nlo stesso percorso di scansione.',
            'fr': 'Demander avant de remplacer les enregistrements\nutilisant le même chemin de scan.'
        },
        'Close the search dialog when searching finishes.': {
            'pl': 'Po zakończeniu wyszukiwania zamknij okno wyszukiwania.',
            'es': 'Cierra el diálogo de búsqueda al terminar.',
            'ru': 'Закрыть диалог поиска после его завершения.',
            'de': 'Den Suchdialog nach Abschluss der Suche schließen.',
            'it': 'Chiudi la finestra di ricerca al termine.',
            'fr': 'Fermer la fenêtre de recherche à la fin.'
        },
        'Show the search results dialog after searching finishes.': {
            'pl': 'Po zakończeniu wyszukiwania pokaż okno wyników wyszukiwania.',
            'es': 'Muestra el diálogo de resultados de búsqueda al terminar.',
            'ru': 'Показать диалог результатов поиска после завершения поиска.',
            'de': 'Den Suchergebnisdialog nach der Suche anzeigen.',
            'it': 'Mostra la finestra dei risultati della ricerca al termine.',
            'fr': 'Afficher la fenêtre des résultats de recherche à la fin.'
        },
        'Select the first search result after searching.': {
            'pl': 'Po wyszukiwaniu zaznacz pierwszy wynik wyszukiwania.',
            'es': 'Selecciona el primer resultado de búsqueda al terminar.',
            'ru': 'Выбрать первый результат поиска после его завершения.',
            'de': 'Nach der Suche den ersten Treffer auswählen.',
            'it': 'Seleziona il primo risultato dopo la ricerca.',
            'fr': 'Sélectionner le premier résultat après la recherche.'
        },
        'Expand records containing matches in the search results dialog.': {
            'pl': 'Rozwijaj rekordy zawierające wyniki w oknie wyników wyszukiwania.',
            'es': 'Expande los registros con coincidencias en los resultados de búsqueda.',
            'ru': 'Разворачивать записи с результатами в окне результатов поиска.',
            'de': 'Datensätze mit Treffern im Ergebnisdialog ausklappen.',
            'it': 'Espandi nel risultato i record che contengono corrispondenze.',
            'fr': 'Développer les enregistrements avec des résultats.'
        },
        'Exclude in scan': {
            'pl': 'Wyklucz ze skanowania',
            'es': 'Excluir del análisis',
            'ru': 'Исключить при сканировании',
            'de': 'Beim Scan ausschließen',
            'it': 'Escludi dalla scansione',
            'fr': 'Exclure de l’analyse'
        },
        'General options': {
            'pl': 'Opcje ogólne',
            'es': 'Opciones generales',
            'ru': 'Общие параметры',
            'de': 'Allgemeine Optionen',
            'it': 'Opzioni generali',
            'fr': 'Options générales'
        },
        'Import "Cathy" data ...': {
            'pl': 'Importuj dane „Cathy” ...',
            'es': 'Importar datos de «Cathy» ...',
            'ru': 'Импортировать данные «Cathy» ...',
            'de': 'Cathy-Daten importieren ...',
            'it': 'Importa i dati di «Cathy» ...',
            'fr': 'Importer les données « Cathy » ...'
        },
        'Import "VVV" csv ...': {
            'pl': 'Importuj plik CSV „VVV” ...',
            'es': 'Importar CSV de «VVV» ...',
            'ru': 'Импортировать CSV «VVV» ...',
            'de': 'VVV-CSV importieren ...',
            'it': 'Importa il CSV di «VVV» ...',
            'fr': 'Importer le fichier CSV « VVV » ...'
        },
        'Node without index!.': {
            'pl': 'Węzeł nie ma indeksu.',
            'es': 'El nodo no tiene índice.',
            'ru': 'У узла нет индекса.',
            'de': 'Der Knoten hat keinen Index.',
            'it': 'Il nodo non ha un indice.',
            'fr': 'Le nœud n’a pas d’index.'
        },
        'Open File': {
            'pl': 'Otwórz plik',
            'es': 'Abrir archivo',
            'ru': 'Открыть файл',
            'de': 'Datei öffnen',
            'it': 'Apri file',
            'fr': 'Ouvrir le fichier'
        },
        'Open Location': {
            'pl': 'Otwórz lokalizację',
            'es': 'Abrir ubicación',
            'ru': 'Открыть расположение',
            'de': 'Speicherort öffnen',
            'it': 'Apri percorso',
            'fr': 'Ouvrir l’emplacement'
        },
        'Path': {
            'pl': 'Ścieżka',
            'es': 'Ruta',
            'ru': 'Путь',
            'de': 'Pfad',
            'it': 'Percorso',
            'fr': 'Chemin'
        },
        'Ask before replacing records with the same scanned path': {
            'pl': 'Pytaj przed zastąpieniem rekordów o tej samej skanowanej ścieżce',
            'es': 'Preguntar antes de reemplazar registros con la misma ruta escaneada',
            'ru': 'Спрашивать перед заменой записей с тем же путем сканирования',
            'de': 'Vor dem Ersetzen von Datensätzen mit demselben Scanpfad fragen',
            'it': 'Chiedi prima di sostituire i record con lo stesso percorso scansionato',
            'fr': 'Demander avant de remplacer les enregistrements ayant le même chemin analysé'
        },
        "Show 'Size' column": {
            'pl': 'Pokaż kolumnę „Rozmiar”',
            'es': 'Mostrar la columna «Tamaño»',
            'ru': 'Показывать столбец «Размер»',
            'de': 'Spalte „Größe“ anzeigen',
            'it': 'Mostra la colonna «Dimensione»',
            'fr': 'Afficher la colonne « Taille »'
        },
        "Show 'Time' column": {
            'pl': 'Pokaż kolumnę „Czas”',
            'es': 'Mostrar la columna «Hora»',
            'ru': 'Показывать столбец «Время»',
            'de': 'Spalte „Zeit“ anzeigen',
            'it': 'Mostra la colonna «Ora»',
            'fr': 'Afficher la colonne « Heure »'
        },
        "Show 'Free' column": {
            'pl': 'Pokaż kolumnę „Wolne”',
            'es': 'Mostrar la columna «Libre»',
            'ru': 'Показывать столбец «Свободно»',
            'de': 'Spalte „Frei“ anzeigen',
            'it': 'Mostra la colonna «Libero»',
            'fr': 'Afficher la colonne « Libre »'
        },
        "Show 'Rec size' column": {
            'pl': 'Pokaż kolumnę „Rozm. rek.”',
            'es': 'Mostrar columna «Tam. reg.»',
            'ru': 'Показывать «Размер зап.»',
            'de': 'Spalte „Dat.größe“ anzeigen',
            'it': 'Mostra la colonna «Dim. rec.»',
            'fr': 'Afficher « Taille rec. »'
        },
        "Show 'Scan path' column": {
            'pl': 'Pokaż kolumnę „Ścieżka skan.”',
            'es': 'Mostrar columna «Ruta escan.»',
            'ru': 'Показывать «Путь скан.»',
            'de': 'Spalte „Scanpfad“ anzeigen',
            'it': 'Mostra «Percorso sc.»',
            'fr': 'Afficher « Chemin scan »'
        },
        "Show 'CD size' column": {
            'pl': 'Pokaż kolumnę „Rozm. CD”',
            'es': 'Mostrar columna «Tam. CD»',
            'ru': 'Показывать «Размер CD»',
            'de': 'Spalte „CD-Größe“ anzeigen',
            'it': 'Mostra la colonna «Dim. CD»',
            'fr': 'Afficher la colonne « Taille CD »'
        },
        "Show 'CD refs' column": {
            'pl': 'Pokaż kolumnę „Ref. CD”',
            'es': 'Mostrar columna «Refs. CD»',
            'ru': 'Показывать «Ссылки CD»',
            'de': 'Spalte „CD-Refs.“ anzeigen',
            'it': 'Mostra la colonna «Rif. CD»',
            'fr': 'Afficher la colonne « Réf. CD »'
        },
        "Show 'FS items' column": {
            'pl': 'Pokaż kolumnę „Elem. FS”',
            'es': 'Mostrar columna «Elem. FS»',
            'ru': 'Показывать «Элем. ФС»',
            'de': 'Spalte „FS-Elemente“ anzeigen',
            'it': 'Mostra la colonna «Elem. FS»',
            'fr': 'Afficher la colonne « Éléments FS »'
        },
        'Show or hide the record file size column.': {
            'pl': 'Pokazuj lub ukrywaj rozmiar pliku rekordu.',
            'es': 'Mostrar u ocultar el tamaño del archivo del registro.',
            'ru': 'Показывать или скрывать размер файла записи.',
            'de': 'Die Größe der Datensatzdatei anzeigen oder ausblenden.',
            'it': 'Mostra o nascondi la dimensione del file del record.',
            'fr': 'Afficher ou masquer la taille du fichier d’enregistrement.'
        },
        'Show or hide the scanned path column.': {
            'pl': 'Pokazuj lub ukrywaj skanowaną ścieżkę.',
            'es': 'Mostrar u ocultar la ruta escaneada.',
            'ru': 'Показывать или скрывать путь сканирования.',
            'de': 'Den Scanpfad anzeigen oder ausblenden.',
            'it': 'Mostra o nascondi il percorso scansionato.',
            'fr': 'Afficher ou masquer le chemin analysé.'
        },
        'Show or hide the extracted Custom Data size column.': {
            'pl': 'Pokazuj lub ukrywaj rozmiar rozpakowanych danych CD.',
            'es': 'Mostrar u ocultar el tamaño de los datos CD extraídos.',
            'ru': 'Показывать или скрывать размер извлеченных данных CD.',
            'de': 'Die Größe der extrahierten CD-Daten anzeigen oder ausblenden.',
            'it': 'Mostra o nascondi la dimensione dei dati CD estratti.',
            'fr': 'Afficher ou masquer la taille des données CD extraites.'
        },
        'Show or hide the Custom Data references column.': {
            'pl': 'Pokazuj lub ukrywaj liczbę odwołań do danych CD.',
            'es': 'Mostrar u ocultar el número de referencias a datos CD.',
            'ru': 'Показывать или скрывать число ссылок на данные CD.',
            'de': 'Die Anzahl der CD-Datenverweise anzeigen oder ausblenden.',
            'it': 'Mostra o nascondi il numero di riferimenti ai dati CD.',
            'fr': 'Afficher ou masquer le nombre de références aux données CD.'
        },
        'Show or hide the file system item count column.': {
            'pl': 'Pokazuj lub ukrywaj liczbę elementów systemu plików.',
            'es': 'Mostrar u ocultar el número de elementos del sistema de archivos.',
            'ru': 'Показывать или скрывать число элементов файловой системы.',
            'de': 'Die Anzahl der Dateisystemelemente anzeigen oder ausblenden.',
            'it': 'Mostra o nascondi il numero di elementi del file system.',
            'fr': 'Afficher ou masquer le nombre d’éléments du système de fichiers.'
        },
        'Sort by record name.': {
            'pl': 'Sortuj według nazwy rekordu.',
            'es': 'Ordenar por nombre del registro.',
            'ru': 'Сортировать по имени записи.',
            'de': 'Nach Datensatzname sortieren.',
            'it': 'Ordina per nome del record.',
            'fr': 'Trier par nom de l’enregistrement.'
        },
        'Sort by total size of files found during scanning.': {
            'pl': 'Sortuj według łącznego rozmiaru plików znalezionych podczas skanowania.',
            'es': 'Ordenar por el tamaño total de los archivos encontrados durante el análisis.',
            'ru': 'Сортировать по общему размеру файлов, найденных при сканировании.',
            'de': 'Nach der Gesamtgröße der beim Scannen gefundenen Dateien sortieren.',
            'it': 'Ordina per dimensione totale dei file trovati durante la scansione.',
            'fr': 'Trier par taille totale des fichiers trouvés lors de l’analyse.'
        },
        'Sort by record creation time.': {
            'pl': 'Sortuj według czasu utworzenia rekordu.',
            'es': 'Ordenar por fecha de creación del registro.',
            'ru': 'Сортировать по времени создания записи.',
            'de': 'Nach Erstellungszeit des Datensatzes sortieren.',
            'it': 'Ordina per data di creazione del record.',
            'fr': 'Trier par date de création de l’enregistrement.'
        },
        'Sort by free space recorded during scanning.': {
            'pl': 'Sortuj według ilości wolnego miejsca zapisanej podczas skanowania.',
            'es': 'Ordenar por el espacio libre registrado durante el análisis.',
            'ru': 'Сортировать по объёму свободного места, записанному при сканировании.',
            'de': 'Nach dem beim Scannen erfassten freien Speicherplatz sortieren.',
            'it': 'Ordina per spazio libero registrato durante la scansione.',
            'fr': 'Trier par espace libre enregistré lors de l’analyse.'
        },
        'Sort by the size of the record file.': {
            'pl': 'Sortuj według rozmiaru pliku rekordu.',
            'es': 'Ordenar por el tamaño del archivo del registro.',
            'ru': 'Сортировать по размеру файла записи.',
            'de': 'Nach Größe der Datensatzdatei sortieren.',
            'it': 'Ordina per dimensione del file del record.',
            'fr': 'Trier par taille du fichier d’enregistrement.'
        },
        'Sort by the path scanned for this record.': {
            'pl': 'Sortuj według ścieżki skanowania tego rekordu.',
            'es': 'Ordenar por la ruta analizada para este registro.',
            'ru': 'Сортировать по пути, просканированному для этой записи.',
            'de': 'Nach dem für diesen Datensatz gescannten Pfad sortieren.',
            'it': 'Ordina per percorso analizzato per questo record.',
            'fr': 'Trier par chemin analysé pour cet enregistrement.'
        },
        'Sort by the size of extracted Custom Data.': {
            'pl': 'Sortuj według rozmiaru rozpakowanych danych niestandardowych.',
            'es': 'Ordenar por el tamaño de los datos personalizados extraídos.',
            'ru': 'Сортировать по размеру извлечённых пользовательских данных.',
            'de': 'Nach Größe der extrahierten benutzerdefinierten Daten sortieren.',
            'it': 'Ordina per dimensione dei dati personalizzati estratti.',
            'fr': 'Trier par taille des données personnalisées extraites.'
        },
        'Sort by the number of Custom Data references.': {
            'pl': 'Sortuj według liczby odwołań do danych niestandardowych.',
            'es': 'Ordenar por número de referencias a los datos personalizados.',
            'ru': 'Сортировать по числу ссылок на пользовательские данные.',
            'de': 'Nach Anzahl der Verweise auf benutzerdefinierte Daten sortieren.',
            'it': 'Ordina per numero di riferimenti ai dati personalizzati.',
            'fr': 'Trier par nombre de références aux données personnalisées.'
        },
        'Sort by the number of file system items.': {
            'pl': 'Sortuj według liczby elementów systemu plików.',
            'es': 'Ordenar por número de elementos del sistema de archivos.',
            'ru': 'Сортировать по количеству элементов файловой системы.',
            'de': 'Nach Anzahl der Dateisystemelemente sortieren.',
            'it': 'Ordina per numero di elementi del file system.',
            'fr': 'Trier par nombre d’éléments du système de fichiers.'
        },
        'Show help tooltips': {
            'pl': 'Pokazuj podpowiedzi pomocy',
            'es': 'Mostrar sugerencias de ayuda',
            'ru': 'Показывать подсказки справки',
            'de': 'Hilfe-Tooltips anzeigen',
            'it': 'Mostra i suggerimenti di aiuto',
            'fr': 'Afficher les info-bulles d’aide'
        },
        'Show info tooltips': {
            'pl': 'Pokazuj podpowiedzi informacyjne',
            'es': 'Mostrar sugerencias informativas',
            'ru': 'Показывать информационные подсказки',
            'de': 'Info-Tooltips anzeigen',
            'it': 'Mostra i suggerimenti informativi',
            'fr': 'Afficher les info-bulles d’information'
        },
        'size   ': {
            'pl': 'rozmiar   ',
            'es': 'tamaño   ',
            'ru': 'размер   ',
            'de': 'Größe   ',
            'it': 'dimensione   ',
            'fr': 'taille   '
        },
        'Searching aborted.': {
            'pl': 'Wyszukiwanie przerwano.',
            'es': 'Búsqueda interrumpida.',
            'ru': 'Поиск прерван.',
            'de': 'Suche abgebrochen.',
            'it': 'Ricerca interrotta.',
            'fr': 'Recherche interrompue.'
        },
        'Scan time': {
            'pl': 'Czas skanowania',
            'es': 'Tiempo de escaneo',
            'ru': 'Время сканирования',
            'de': 'Scanzeit',
            'it': 'Tempo di scansione',
            'fr': 'Temps d’analyse',
        },
        'CDE time': {
            'pl': 'Czas CDE',
            'es': 'Tiempo CDE',
            'ru': 'Время CDE',
            'de': 'CDE-Zeit',
            'it': 'Tempo CDE',
            'fr': 'Temps CDE',
        },
        'Creation host': {
            'pl': 'Host utworzenia',
            'es': 'Host de creación',
            'ru': 'Хост создания',
            'de': 'Erstellungsrechner',
            'it': 'Host di creazione',
            'fr': 'Hôte de création',
        },
        'Creation time': {
            'pl': 'Czas utworzenia',
            'es': 'Hora de creación',
            'ru': 'Время создания',
            'de': 'Erstellungszeit',
            'it': 'Ora di creazione',
            'fr': 'Heure de création',
        },
        'Scanned path': {
            'pl': 'Skanowana ścieżka',
            'es': 'Ruta escaneada',
            'ru': 'Путь сканирования',
            'de': 'Scanpfad',
            'it': 'Percorso scansionato',
            'fr': 'Chemin analysé',
        },
        'Scanned space': {
            'pl': 'Zajętość skanowana',
            'es': 'Espacio escaneado',
            'ru': 'Объём сканирования',
            'de': 'Erfasster Speicherplatz',
            'it': 'Spazio scansionato',
            'fr': 'Espace analysé',
        },
        'Scanned data size': {
            'pl': 'Rozmiar skanowanych danych',
            'es': 'Tamaño de datos escaneados',
            'ru': 'Размер просканированных данных',
            'de': 'Größe der erfassten Daten',
            'it': 'Dimensione dei dati scansionati',
            'fr': 'Taille des données analysées',
        },
        'Scanned files': {
            'pl': 'Zeskanowane pliki',
            'es': 'Archivos escaneados',
            'ru': 'Просканированные файлы',
            'de': 'Gescannte Dateien',
            'it': 'File scansionati',
            'fr': 'Fichiers analysés',
        },
        'Scanned folders': {
            'pl': 'Zeskanowane foldery',
            'es': 'Carpetas escaneadas',
            'ru': 'Просканированные папки',
            'de': 'Gescannte Ordner',
            'it': 'Cartelle scansionate',
            'fr': 'Dossiers analysés',
        },
        'Version': {
            'pl': 'Wersja',
            'es': 'Versión',
            'ru': 'Версия',
            'de': 'Version',
            'it': 'Versione',
            'fr': 'Version',
        },
        'Free space': {
            'pl': 'Wolne miejsce',
            'es': 'Espacio libre',
            'ru': 'Свободное место',
            'de': 'Freier Speicherplatz',
            'it': 'Spazio libero',
            'fr': 'Espace libre',
        },
        'Free': {
            'pl': 'Wolne',
            'es': 'Libre',
            'ru': 'Свободно',
            'de': 'Frei',
            'it': 'Libero',
            'fr': 'Libre',
        },
        'Filesystem items': {
            'pl': 'Elementy systemu plików',
            'es': 'Elementos del sistema de archivos',
            'ru': 'Элементы файловой системы',
            'de': 'Dateisystemelemente',
            'it': 'Elementi del file system',
            'fr': 'Éléments du système de fichiers',
        },
        'Unique file names': {
            'pl': 'Unikalne nazwy plików',
            'es': 'Nombres de archivo únicos',
            'ru': 'Уникальные имена файлов',
            'de': 'Eindeutige Dateinamen',
            'it': 'Nomi file univoci',
            'fr': 'Noms de fichier uniques',
        },
        'Custom data': {
            'pl': 'Dane niestandardowe',
            'es': 'Datos personalizados',
            'ru': 'Пользовательские данные',
            'de': 'Benutzerdaten',
            'it': 'Dati personalizzati',
            'fr': 'Données personnalisées',
        },
        'Items': {
            'pl': 'elementów',
            'es': 'elementos',
            'ru': 'элементов',
            'de': 'Elemente',
            'it': 'elementi',
            'fr': 'éléments',
        },
        'References': {
            'pl': 'odwołań',
            'es': 'referencias',
            'ru': 'ссылок',
            'de': 'Verweise',
            'it': 'riferimenti',
            'fr': 'références',
        },
        'CDE errors': {
            'pl': 'Błędy CDE',
            'es': 'Errores CDE',
            'ru': 'Ошибки CDE',
            'de': 'CDE-Fehler',
            'it': 'Errori CDE',
            'fr': 'Erreurs CDE',
        },
        'Internals': {
            'pl': 'Wewnętrzne',
            'es': 'Internos',
            'ru': 'Внутреннее',
            'de': 'Intern',
            'it': 'Interni',
            'fr': 'Internes',
        },
        'Compressed': {
            'pl': 'Skompresowane',
            'es': 'Comprimido',
            'ru': 'Сжато',
            'de': 'Komprimiert',
            'it': 'Compresso',
            'fr': 'Compressé',
        },
        'Serialized': {
            'pl': 'Serializowane',
            'es': 'Serializado',
            'ru': 'Сериализовано',
            'de': 'Serialisiert',
            'it': 'Serializzato',
            'fr': 'Sérialisé',
        },
        'Original': {
            'pl': 'Oryginalne',
            'es': 'Original',
            'ru': 'Исходное',
            'de': 'Original',
            'it': 'Originale',
            'fr': 'Original',
        },
        'Compression time': {
            'pl': 'Czas kompresji',
            'es': 'Tiempo de compresión',
            'ru': 'Время сжатия',
            'de': 'Komprimierungszeit',
            'it': 'Tempo di compressione',
            'fr': 'Temps de compression',
        },
        'Header': {
            'pl': 'Nagłówek',
            'es': 'Encabezado',
            'ru': 'Заголовок',
            'de': 'Kopfzeile',
            'it': 'Intestazione',
            'fr': 'En-tête',
        },
        'Header Info': {
            'pl': 'Dane nagłówka',
            'es': 'Info encabezado',
            'ru': 'Данные заголовка',
            'de': 'Kopfdaten',
            'it': 'Info intest.',
            'fr': 'Info en-tête',
        },
        'Filestructure': {
            'pl': 'Struktura',
            'es': 'Estructura',
            'ru': 'Структура',
            'de': 'Struktur',
            'it': 'Struttura',
            'fr': 'Structure',
        },
        'File Names': {
            'pl': 'Nazwy plików',
            'es': 'Nombres de archivo',
            'ru': 'Имена файлов',
            'de': 'Dateinamen',
            'it': 'Nomi file',
            'fr': 'Noms de fichier',
        },
        'CDE Rules': {
            'pl': 'Reguły CDE',
            'es': 'Reglas CDE',
            'ru': 'Правила CDE',
            'de': 'CDE-Regeln',
            'it': 'Regole CDE',
            'fr': 'Règles CDE',
        },
        'Rule': {
            'pl': 'Reguła',
            'es': 'Regla',
            'ru': 'Правило',
            'de': 'Regel',
            'it': 'Regola',
            'fr': 'Règle',
        },
        'Size': {
            'pl': 'Rozmiar',
            'es': 'Tamaño',
            'ru': 'Размер',
            'de': 'Größe',
            'it': 'Dimensione',
            'fr': 'Taille',
        },
        'Unique items': {
            'pl': 'Unikalne elementy',
            'es': 'Elementos únicos',
            'ru': 'Уникальные элементы',
            'de': 'Eindeutige Elemente',
            'it': 'Elementi univoci',
            'fr': 'Éléments uniques',
        },
        'Extraction time': {
            'pl': 'Czas ekstrakcji',
            'es': 'Tiempo de extracción',
            'ru': 'Время извлечения',
            'de': 'Extraktionszeit',
            'it': 'Tempo di estrazione',
            'fr': 'Temps d’extraction',
        },
        'Errors': {
            'pl': 'Błędy',
            'es': 'Errores',
            'ru': 'Ошибки',
            'de': 'Fehler',
            'it': 'Errori',
            'fr': 'Erreurs',
        },
        'Custom Data Extractors and rules': {
            'pl': 'Ekstraktory danych i reguły',
            'es': 'Extractores de datos y reglas',
            'ru': 'Экстракторы данных и правила',
            'de': 'Datenextraktoren und Regeln',
            'it': 'Estrattori dati e regole',
            'fr': 'Extracteurs de données et règles',
        },
        'Minimum size': {
            'pl': 'Min. rozmiar',
            'es': 'Tamaño mínimo',
            'ru': 'Мин. размер',
            'de': 'Mindestgröße',
            'it': 'Dimensione min.',
            'fr': 'Taille min.',
        },
        'Maximum size': {
            'pl': 'Maks. rozmiar',
            'es': 'Tamaño máximo',
            'ru': 'Макс. размер',
            'de': 'Maximalgröße',
            'it': 'Dimensione max.',
            'fr': 'Taille max.',
        },
        'Command': {
            'pl': 'Polecenie',
            'es': 'Comando',
            'ru': 'Команда',
            'de': 'Befehl',
            'it': 'Comando',
            'fr': 'Commande',
        },
        'Timeout': {
            'pl': 'Limit czasu',
            'es': 'Tiempo límite',
            'ru': 'Тайм-аут',
            'de': 'Zeitlimit',
            'it': 'Timeout',
            'fr': 'Délai max.',
        },
        'File extensions': {
            'pl': 'Rozszerzenia plików',
            'es': 'Extensiones de archivo',
            'ru': 'Расширения файлов',
            'de': 'Dateierweiterungen',
            'it': 'Estensioni file',
            'fr': 'Extensions de fichier',
        },
        'Shell': {
            'pl': 'powłoka',
            'es': 'shell',
            'ru': 'оболочка',
            'de': 'Shell',
            'it': 'shell',
            'fr': 'shell',
        },
        'names': {
            'pl': 'Nazwy',
            'es': 'Nombres',
            'ru': 'Имена',
            'de': 'Namen',
            'it': 'Nomi',
            'fr': 'Noms',
        },
        'codes': {
            'pl': 'Typy',
            'es': 'Tipos',
            'ru': 'Типы',
            'de': 'Typen',
            'it': 'Tipi',
            'fr': 'Types',
        },
        'sizes': {
            'pl': 'Rozmiary',
            'es': 'Tamaños',
            'ru': 'Размеры',
            'de': 'Größen',
            'it': 'Dimensioni',
            'fr': 'Tailles',
        },
        'mtimes': {
            'pl': 'Czasy',
            'es': 'Fechas',
            'ru': 'Время',
            'de': 'Zeiten',
            'it': 'Orari',
            'fr': 'Dates',
        },
        'cd_indexes': {
            'pl': 'Indeksy CD',
            'es': 'Índices CD',
            'ru': 'Индексы CD',
            'de': 'CD-Indizes',
            'it': 'Indici CD',
            'fr': 'Index CD',
        },
        'parents': {
            'pl': 'Rodzice',
            'es': 'Padres',
            'ru': 'Родители',
            'de': 'Eltern',
            'it': 'Genitori',
            'fr': 'Parents',
        }
    }

    def __init__(self):
        pass

    def set(self,lang_id):
        self.lang_id=lang_id

    def STR(self,str_par,new_lang=None):
        try:
            return self.STR_DICT[str_par][self.lang_dict[new_lang if new_lang else self.lang_id]]
        except:
            try:
                return self.STR_DICT[str_par]["en"]
            except:
                return str_par

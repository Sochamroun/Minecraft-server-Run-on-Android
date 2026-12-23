      let selectedFile = '';
      let currentDir = '';
      let csrfToken = '';
      let pluginPage = 1;
      let pluginTotalPages = 1;
      let pluginQuery = '';

      async function api(path, data) {
        const headers = { 'Content-Type': 'application/json' };
        if (data && csrfToken) {
          headers['X-CSRF-Token'] = csrfToken;
        }

        const response = await fetch(path, {
          method: data ? 'POST' : 'GET',
          headers,
          body: data ? JSON.stringify(data) : undefined,
        });
        const result = await response.json();

        if (!response.ok) {
          throw Error(result.error || 'Request failed');
        }

        return result;
      }

      function setPanelVisible(visible) {
        document.querySelectorAll('nav, .view, .panel-footer').forEach((item) => {
          item.hidden = !visible;
        });
        document.getElementById('loginCard').hidden = visible;
      }

      async function initialize() {
        try {
          const response = await fetch('/api/auth/config');
          const config = await response.json();

          if (config.required) {
            setPanelVisible(false);
            document.getElementById('loginForm').addEventListener('submit', async (event) => {
              event.preventDefault();
              const error = document.getElementById('loginError');

              try {
                const result = await api('/api/auth/login', {
                  password: document.getElementById('panelPassword').value,
                });
                csrfToken = result.csrf;
                document.getElementById('panelPassword').value = '';
                setPanelVisible(true);
                startPanel();
              } catch (loginError) {
                error.textContent = loginError.message;
              }
            });
            return;
          }

          startPanel();
        } catch (error) {
          note('Could not load panel security settings: ' + error.message);
        }
      }

      function startPanel() {
        refresh();
        getlogs();
        setInterval(refresh, 2000);
        setInterval(getlogs, 1800);
      }

      function note(message) {
        document.getElementById('notice').textContent = message;
      }

      function showView(which) {
        document.querySelectorAll('.view').forEach((view) => {
          view.classList.toggle('active', view.id === which);
        });

        for (const [id, view] of [
          ['navdash', 'dashboard'],
          ['naveditor', 'editor'],
          ['navplugins', 'plugins'],
        ]) {
          const button = document.getElementById(id);
          button.classList.toggle('active', which === view);
          button.setAttribute('aria-pressed', String(which === view));
        }

        if (which === 'editor') {
          loadDirectory();
        }
        if (which === 'plugins') {
          loadInstalledPlugins();
          syncPluginFolder();
        }
      }

      function fmt(seconds) {
        return [
          Math.floor(seconds / 3600),
          Math.floor((seconds % 3600) / 60),
          seconds % 60,
        ].map((value) => String(value).padStart(2, '0')).join(':');
      }

      async function refresh() {
        try {
          const data = await api('/api/status');
          state.textContent = data.state;
          up.textContent = fmt(data.uptime);
          players.textContent = data.players == null
            ? 'Unknown'
            : (data.max_players == null
              ? String(data.players)
              : data.players + ' / ' + data.max_players);
          ram.textContent = data.ram == null ? 'Unknown' : data.ram + ' MB';
          freeram.textContent = data.free_ram == null ? 'Unknown' : data.free_ram + ' MB';
          pid.textContent = data.pid || '—';
          jpid.textContent = data.java_pid || '—';
          folderline.textContent = data.folder + ' • ' + data.jar;
          folder.textContent = data.folder;
          jar.textContent = data.jar;
          script.textContent = data.script;
          heap.textContent = data.heap;
          editorfolder.textContent = data.folder;
          document.getElementById('pluginserver').textContent = data.folder;
          document.getElementById('plugindir').textContent = data.folder + '/plugins';

          if (!document.getElementById('folders').dataset.loaded) {
            renderFolders(data.folders);
          }
        } catch (error) {
          note(error.message);
        }
      }

      function renderFolders(items) {
        const root = document.getElementById('folders');
        root.innerHTML = '';
        root.dataset.loaded = '1';

        if (!items.length) {
          root.textContent = 'No valid server folder found. A folder must contain server.jar and start.sh.';
          return;
        }

        for (const item of items) {
          const row = document.createElement('div');
          row.className = 'folder';

          const info = document.createElement('div');
          const button = document.createElement('button');
          button.className = 'blue';
          button.textContent = 'Use server';
          info.textContent = item.path + ' [server.jar] [start.sh]';
          button.onclick = async () => {
            try {
              const result = await api('/api/select', {
                path: item.path,
                jar: 'server.jar',
              });
              note(result.message);
              root.dataset.loaded = '';
              selectedFile = '';
              currentDir = '';
              document.getElementById('editorbox').hidden = true;
              refresh();
              loadDirectory();
            } catch (error) {
              note(error.message);
            }
          };

          row.append(info, button);
          root.append(row);
        }
      }

      async function act(action) {
        if (action === 'restart' && !confirm('Restart Minecraft server? It will stop and start again.')) {
          return;
        }
        if (action === 'force' && !confirm(
          'Force stop the Minecraft server now? This sends SIGKILL and may interrupt server writes. Use regular Stop when possible.',
        )) {
          return;
        }

        try {
          const result = await api('/api/' + action, {});
          note(result.message);
          setTimeout(refresh, 500);
        } catch (error) {
          note(error.message);
        }
      }

      async function send() {
        const input = document.getElementById('cmd');
        const command = input.value.trim();
        if (!command) return;

        try {
          const result = await api('/api/command', { command });
          note(result.message);
          input.value = '';
          getlogs();
        } catch (error) {
          note(error.message);
        }
      }

      async function scan() {
        try {
          const result = await api('/api/scan');
          renderFolders(result.folders);
          note('Scan complete');
        } catch (error) {
          note(error.message);
        }
      }

      async function getlogs() {
        try {
          const result = await api('/api/logs');
          logs.textContent = result.logs.join('\n') || 'No output yet';
          logs.scrollTop = logs.scrollHeight;
        } catch (error) {
          note(error.message);
        }
      }

      function node(tag, className, text) {
        const element = document.createElement(tag);
        if (className) element.className = className;
        if (text !== undefined) element.textContent = text;
        return element;
      }

      async function loadDirectory() {
        try {
          const data = await api('/api/browse?path=' + encodeURIComponent(currentDir));
          currentDir = data.path;
          document.getElementById('editorfolder').textContent = data.folder;
          document.getElementById('breadcrumb').textContent = data.path
            ? '/' + data.path.split('/').join('/')
            : '/ (server root)';

          const root = document.getElementById('fileentries');
          root.innerHTML = '';
          if (!data.entries.length) {
            root.append(node('div', 'muted', 'This folder is empty.'));
            return;
          }

          for (const item of data.entries) {
            const row = node('div', 'entry');
            const main = node('div', 'entry-main');
            const icon = item.type === 'dir' ? '📁 ' : '📄 ';
            const name = node('div', 'entry-name', icon + item.name);
            const actions = node('div', 'entry-actions');
            main.append(name);

            if (item.type === 'dir') {
              const open = node('button', 'blue', 'Open');
              open.onclick = () => {
                currentDir = [currentDir, item.name].filter(Boolean).join('/');
                selectedFile = '';
                document.getElementById('editorbox').hidden = true;
                loadDirectory();
              };
              actions.append(open);
            } else {
              const open = node('button', 'blue', 'Edit');
              open.onclick = () => openFile(item.path);
              actions.append(open);
            }

            const remove = node('button', 'danger', 'Delete');
            remove.onclick = () => deleteEntry(item);
            actions.append(remove);
            row.append(main, actions);
            root.append(row);
          }
        } catch (error) {
          document.getElementById('filestatus').textContent = error.message;
        }
      }

      function goUp() {
        if (!currentDir) return;
        currentDir = currentDir.split('/').slice(0, -1).join('/');
        selectedFile = '';
        document.getElementById('editorbox').hidden = true;
        loadDirectory();
      }

      async function openFile(path) {
        try {
          const data = await api('/api/file?path=' + encodeURIComponent(path));
          selectedFile = data.path;
          document.getElementById('filecontent').value = data.content;
          document.getElementById('openedpath').textContent = data.path;
          document.getElementById('editorbox').hidden = false;
          document.getElementById('filestatus').textContent =
            'Opened ' + data.path + ' (' + data.size + ' bytes)';
        } catch (error) {
          document.getElementById('filestatus').textContent = error.message;
        }
      }

      async function saveFile() {
        if (!selectedFile) return;
        if (!confirm('Save changes to ' + selectedFile + '?')) return;

        try {
          const result = await api('/api/file', {
            path: selectedFile,
            content: document.getElementById('filecontent').value,
          });
          document.getElementById('filestatus').textContent = result.message;
        } catch (error) {
          document.getElementById('filestatus').textContent = error.message;
        }
      }

      async function deleteEntry(item) {
        const message = item.type === 'dir'
          ? 'Delete folder ' + item.path + ' and everything inside it?'
          : 'Delete file ' + item.path + '?';
        if (!confirm(message)) return;

        try {
          const result = await api('/api/delete', { path: item.path });
          document.getElementById('filestatus').textContent = result.message;
          if (selectedFile === item.path) {
            selectedFile = '';
            document.getElementById('editorbox').hidden = true;
          }
          loadDirectory();
        } catch (error) {
          document.getElementById('filestatus').textContent = error.message;
        }
      }

      async function uploadFiles(files) {
        if (!files || !files.length) return;

        for (const file of files) {
          try {
            const encoded = await new Promise((resolve, reject) => {
              const reader = new FileReader();
              reader.onload = () => resolve(String(reader.result).split(',')[1]);
              reader.onerror = reject;
              reader.readAsDataURL(file);
            });
            const result = await api('/api/upload', {
              directory: currentDir,
              name: file.name,
              data: encoded,
            });
            document.getElementById('filestatus').textContent = result.message;
          } catch (error) {
            document.getElementById('filestatus').textContent = 'Upload failed: ' + error.message;
            break;
          }
        }

        document.getElementById('uploadfiles').value = '';
        loadDirectory();
      }

      async function syncPluginFolder() {
        try {
          const data = await api('/api/status');
          document.getElementById('pluginserver').textContent = data.folder;
          document.getElementById('plugindir').textContent = data.plugin_directory;
        } catch (error) {
          document.getElementById('pluginstatus').textContent = error.message;
        }
      }

      function renderPluginPagination() {
        const root = document.getElementById('pluginpagination');
        root.innerHTML = '';
        if (!pluginQuery) return;

        const back = node('button', 'blue', '‹ Back');
        back.disabled = pluginPage <= 1;
        back.onclick = () => searchPlugins(pluginPage - 1);

        const label = node('span', 'muted', 'Page ' + pluginPage + ' / ' + pluginTotalPages);

        const next = node('button', 'blue', 'Next ›');
        next.disabled = pluginPage >= pluginTotalPages;
        next.onclick = () => searchPlugins(pluginPage + 1);

        root.append(back, label, next);
      }

      async function searchPlugins(page = 1) {
        const query = document.getElementById('pluginquery').value.trim();
        const loader = document.getElementById('pluginloader').value;
        const gameVersion = document.getElementById('pluginmcversion').value.trim();
        const status = document.getElementById('pluginstatus');

        if (!/^[0-9]+\.[0-9]+(?:\.[0-9]+)?$/.test(gameVersion)) {
          status.textContent = 'Enter a valid Minecraft version, for example 1.21.4.';
          return;
        }

        const searchKey = [query, loader, gameVersion].join('|');
        if (searchKey !== pluginQuery) {
          pluginQuery = searchKey;
          page = 1;
        }
        pluginPage = Math.max(1, Math.min(1000, Number(page) || 1));

        const box = document.getElementById('pluginresults');
        box.innerHTML = '';
        document.getElementById('pluginpagination').innerHTML = '';
        status.textContent =
          'Searching compatible plugins on Modrinth • Page ' + pluginPage + '…';

        try {
          const url = '/api/plugins/search?q=' + encodeURIComponent(query)
            + '&loader=' + encodeURIComponent(loader)
            + '&game_version=' + encodeURIComponent(gameVersion)
            + '&page=' + pluginPage;
          const data = await api(url);
          pluginTotalPages = Math.max(1, Math.min(1000, Math.ceil((data.total_hits || 0) / 20)));

          if (pluginPage > pluginTotalPages && data.total_hits > 0) {
            return searchPlugins(pluginTotalPages);
          }

          status.textContent = (data.total_hits || 0).toLocaleString()
            + ' compatible plugin result(s) • Page ' + pluginPage + ' / ' + pluginTotalPages
            + ' • Minecraft ' + gameVersion + ' • ' + loader;

          if (!data.hits.length) {
            box.textContent = 'No compatible plugins found. Check the Minecraft version and loader.';
            renderPluginPagination();
            return;
          }

          for (const plugin of data.hits) {
            const card = node('div', 'plugin-card');
            const head = node('div', 'plugin-card-head');
            const image = document.createElement('img');
            image.src = plugin.icon_url || '';
            image.alt = '';
            image.onerror = () => image.remove();

            const info = node('div', '');
            info.append(
              node('strong', '', plugin.title),
              node(
                'div',
                'muted',
                (plugin.author ? 'by ' + plugin.author + ' • ' : '')
                  + Number(plugin.downloads || 0).toLocaleString() + ' downloads',
              ),
            );
            head.append(image, info);
            card.append(head, node('p', 'muted', plugin.description || ''));

            const controls = node('div', 'row');
            const versions = node('select');
            versions.style.flex = '1';
            versions.append(new Option('Loading compatible versions…', ''));

            const install = node('button', 'go', 'Install selected version');
            install.disabled = true;
            controls.append(versions, install);
            card.append(controls);
            box.append(card);

            (async () => {
              try {
                const versionData = await api(
                  '/api/plugins/versions?project=' + encodeURIComponent(plugin.project_id)
                    + '&loader=' + encodeURIComponent(loader)
                    + '&game_version=' + encodeURIComponent(gameVersion),
                );
                versions.innerHTML = '';

                if (!versionData.versions.length) {
                  versions.append(new Option('No compatible JAR versions', ''));
                  return;
                }

                for (const version of versionData.versions) {
                  const label = version.version + ' • ' + version.version_type
                    + (version.game_versions && version.game_versions.length
                      ? ' • MC ' + version.game_versions.slice(0, 3).join(', ')
                      : '');
                  versions.append(new Option(label, version.id));
                }
                install.disabled = false;
              } catch (error) {
                versions.innerHTML = '';
                versions.append(new Option('Could not load versions', ''));
                status.textContent = error.message;
              }
            })();

            install.onclick = async () => {
              const versionId = versions.value;
              if (!versionId) return;
              if (!confirm('Install this plugin into the selected server plugins folder?')) return;

              install.disabled = true;
              install.textContent = 'Installing…';
              try {
                const result = await api('/api/plugins/install', {
                  project: plugin.project_id,
                  version_id: versionId,
                  replace: true,
                });
                status.textContent = 'Installed ' + result.filename
                  + ' • ' + Math.ceil(result.size / 1024) + ' KB';
                loadInstalledPlugins();
              } catch (error) {
                status.textContent = error.message;
              } finally {
                install.disabled = false;
                install.textContent = 'Install selected version';
              }
            };
          }

          renderPluginPagination();
        } catch (error) {
          status.textContent = error.message;
        }
      }

      async function loadInstalledPlugins() {
        const root = document.getElementById('installedplugins');
        if (!root) return;

        try {
          const data = await api('/api/plugins/installed');
          root.innerHTML = '';
          if (!data.plugins.length) {
            root.textContent = 'No plugins installed in ' + data.directory;
            return;
          }

          for (const plugin of data.plugins) {
            const row = node('div', 'entry');
            const main = node('div', 'entry-main');
            const name = node(
              'div',
              'entry-name',
              '🧩 ' + plugin.name + ' • ' + Math.ceil(plugin.size / 1024) + ' KB',
            );
            const actions = node('div', 'entry-actions');
            const find = node('button', 'blue', 'Find update');
            const remove = node('button', 'danger', 'Remove');

            main.append(name);
            find.onclick = () => {
              document.getElementById('pluginquery').value = plugin.name.replace(/\.jar$/i, '');
              searchPlugins();
              document.getElementById('pluginquery').scrollIntoView({
                behavior: 'smooth',
                block: 'center',
              });
            };
            actions.append(find, remove);
            remove.onclick = async () => {
              if (!confirm('Remove ' + plugin.name + ' from this server?')) return;
              try {
                const result = await api('/api/plugins/remove', { name: plugin.name });
                document.getElementById('pluginstatus').textContent = result.message;
                loadInstalledPlugins();
              } catch (error) {
                document.getElementById('pluginstatus').textContent = error.message;
              }
            };

            row.append(main, actions);
            root.append(row);
          }
        } catch (error) {
          root.textContent = error.message;
        }
      }

      initialize();

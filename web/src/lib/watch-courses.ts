import type { Plugin, ViteDevServer } from 'vite';

const WATCHED = /\.(ya?ml|md)$/i;

/**
 * Makes a newly added, changed or deleted course show up during `astro dev`.
 *
 * The course files live outside the Astro project root, so nothing in the module
 * graph depends on them and Vite would never notice an edit. Two things have to
 * happen for a change to become visible:
 *
 *  1. Astro's route cache has to be dropped, or a page keeps serving whatever
 *     `getStaticPaths()` returned the first time it ran. Astro clears that cache
 *     when it sees `astro:content-changed` on the SSR channel, which is the same
 *     signal its own content layer sends. That name is an Astro internal, so the
 *     send is guarded: if a later version drops it, the dev server still starts
 *     and only the live refresh is lost.
 *  2. Any browser already looking at the page has to reload.
 */
export function watchCourses(coursesDir: string): Plugin {
  return {
    name: 'st-course-viewer:watch-courses',
    apply: 'serve',
    configureServer(server: ViteDevServer) {
      server.watcher.add(coursesDir);

      const refresh = () => {
        try {
          server.environments.ssr?.hot.send('astro:content-changed', {});
        } catch {
          // Astro renamed or removed the signal; the reload below still helps.
        }
        server.environments.client?.hot.send({ type: 'full-reload', path: '*' });
      };

      const onFile = (file: string) => {
        if (!file.startsWith(coursesDir)) return;
        if (!WATCHED.test(file)) return;
        refresh();
      };

      const onDir = (dir: string) => {
        if (dir.startsWith(coursesDir)) refresh();
      };

      server.watcher.on('add', onFile);
      server.watcher.on('change', onFile);
      server.watcher.on('unlink', onFile);
      server.watcher.on('addDir', onDir);
      server.watcher.on('unlinkDir', onDir);
    },
  };
}

// Frontend build for the example site.
//
// The framework's own `yarn build` only compiles `vj4/ui`; it never scans your
// project. This is the counterpart an application needs to have its own Stylus
// compiled: styles go in, `../static/app.css` comes out, and the template links
// it with `app_static_url('app.css')`.
const fs = require('fs');
const path = require('path');
const MiniCssExtractPlugin = require('mini-css-extract-plugin');

// Where the framework's frontend source lives. `vj4` is a Python package, so
// Node cannot resolve it by name — point at it explicitly:
//   - in this repository: <repo>/vj4/ui, three levels up from here
//     (frontend -> example_site -> examples -> <repo>)
//   - installed elsewhere: set VJ_UI=/path/to/vj4/ui
const VJ_UI = process.env.VJ_UI
  ? path.resolve(process.env.VJ_UI)
  : path.resolve(__dirname, '..', '..', '..', 'vj4', 'ui');

if (!fs.existsSync(VJ_UI)) {
  throw new Error(
    `Cannot find the framework UI at ${VJ_UI}. `
    + 'Set VJ_UI=/path/to/vj4/ui (the ui/ directory of the framework).'
  );
}

module.exports = {
  mode: 'production',
  context: __dirname,
  entry: './src/index.js',
  output: {
    // Served at /app-static/ by the framework (the site's STATIC_DIR).
    path: path.resolve(__dirname, '..', 'static'),
    filename: 'app.js',
  },
  resolve: {
    // Same alias the framework uses, so `~vj/...` imports work in both.
    alias: { vj: VJ_UI },
  },
  plugins: [
    new MiniCssExtractPlugin({ filename: 'app.css' }),
  ],
  module: {
    rules: [
      {
        test: /\.styl$/,
        use: [
          MiniCssExtractPlugin.loader,
          'css-loader',
          {
            loader: 'stylus-loader',
            options: {
              // Inject the framework's variables/typography/functions
              // ($primary-color, ...). This is the framework's iconfont-free
              // layer; injecting `common.inc.styl` instead would pull in
              // generated partials that only the framework's own webpack can
              // resolve.
              import: [path.join(VJ_UI, 'common', 'globals.inc.styl')],
            },
          },
        ],
      },
      {
        test: /\.(png|jpe?g|gif|svg|woff2?|ttf|eot)$/,
        loader: 'file-loader',
        options: {
          name: 'assets/[name].[ext]?[hash]',
          esModule: false,
        },
      },
    ],
  },
};

import setuptools

setuptools.setup(name='vj4',
                 version='4.0',
                 author='NetEssX',
                 description='A framework for building web applications',
                 license='AGPL-3.0',
                 keywords='framework web aiohttp',
                 packages=setuptools.find_packages(include=['vj4', 'vj4.*']),
                 include_package_data=True,
                 package_data={
                   'vj4': ['locale/*.yaml',
                           'ui/templates/*.html',
                           'plugins/*/templates/*.html',
                           'constant/*.py',
                           '.uibuild/*'],
                 },
                 entry_points={
                   'console_scripts': ['vj4-server=vj4.server:main'],
                 },
                 install_requires=open('requirements.txt').readlines(),
                 test_suite='vj4.test')

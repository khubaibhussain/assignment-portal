FROM jenkins/jenkins:lts

USER root
COPY plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt

COPY init.groovy.d/01-setup.groovy /usr/share/jenkins/ref/init.groovy.d/01-setup.groovy
RUN chown -R jenkins:jenkins /usr/share/jenkins/ref

USER jenkins
ENV JAVA_OPTS="-Djenkins.install.runSetupWizard=false"

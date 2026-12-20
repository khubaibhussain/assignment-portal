import jenkins.model.*
import hudson.security.*
import hudson.slaves.*
import hudson.triggers.SCMTrigger
import hudson.plugins.git.*
import org.jenkinsci.plugins.workflow.job.WorkflowJob
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition

def instance = Jenkins.get()

// 1. Admin user and security realm
def adminUser = System.getenv("JENKINS_ADMIN_USER") ?: "admin"
def adminPass = System.getenv("JENKINS_ADMIN_PASSWORD") ?: "admin123"

if (!(instance.getSecurityRealm() instanceof HudsonPrivateSecurityRealm)) {
    def realm = new HudsonPrivateSecurityRealm(false)
    realm.createAccount(adminUser, adminPass)
    instance.setSecurityRealm(realm)
}

def strategy = new FullControlOnceLoggedInAuthorizationStrategy()
strategy.setAllowAnonymousRead(false)
instance.setAuthorizationStrategy(strategy)

// 2. Disable built-in executors on Controller (must be 0)
instance.setNumExecutors(0)
instance.setSlaveAgentPort(50000)

// 3. Jenkins public URL
def publicUrl = System.getenv("JENKINS_PUBLIC_URL") ?: "http://localhost:8081/"
def jlc = JenkinsLocationConfiguration.get()
jlc.setUrl(publicUrl)
jlc.save()

// 4. Create permanent inbound Agent node (fa23-bse-041-linux)
def agentName = System.getenv("AGENT_NODE_NAME") ?: "fa23-bse-041-linux"
def agentLabel = System.getenv("AGENT_LABEL") ?: "fa23-bse-041-linux"
def agentWorkDir = System.getenv("AGENT_WORKDIR") ?: "/home/jenkins/agent"
def agentExecutors = (System.getenv("AGENT_EXECUTORS") ?: "2") as int

if (instance.getNode(agentName) == null) {
    def launcher = new JNLPLauncher(true)
    def node = new DumbSlave(
        agentName,
        agentWorkDir,
        launcher
    )
    node.setNumExecutors(agentExecutors)
    node.setMode(hudson.model.Node.Mode.NORMAL)
    node.setLabelString(agentLabel)
    node.setRetentionStrategy(new RetentionStrategy.Always())
    node.setNodeDescription("Docker Jenkins Agent for FA23-BSE-041")
    instance.addNode(node)
    println("--> Created Jenkins Agent node: ${agentName} (label=${agentLabel}, executors=${agentExecutors})")
} else {
    println("--> Jenkins Agent node already exists: ${agentName}")
}

// 5. Create Pipeline job (fa23-bse-041-assignment-pipeline)
def jobName = System.getenv("PIPELINE_JOB_NAME") ?: "fa23-bse-041-assignment-pipeline"
def repoUrl = System.getenv("GITHUB_REPO_URL") ?: "https://github.com/khubaibhussain/assignment-portal.git"
def repoBranch = System.getenv("GITHUB_BRANCH") ?: "*/main"

if (instance.getItem(jobName) == null) {
    def job = instance.createProject(WorkflowJob.class, jobName)
    job.setDescription("CSC418 Assignment 3 CI Pipeline for FA23-BSE-041")

    def scm = new GitSCM(
        GitSCM.createRepoList(repoUrl, null),
        [new BranchSpec(repoBranch)],
        false,
        [],
        null,
        null,
        []
    )
    def flowDef = new CpsScmFlowDefinition(scm, "Jenkinsfile")
    flowDef.setLightweight(false)
    job.setDefinition(flowDef)

    // Enable automatic SCM Polling every ~2 minutes
    job.addTrigger(new SCMTrigger("H/2 * * * *"))
    job.save()
    println("--> Created Pipeline job: ${jobName} (${repoUrl} @ ${repoBranch})")
} else {
    println("--> Pipeline job already exists: ${jobName}")
}

instance.save()
println("--> Jenkins Controller initialization complete (built-in executors = ${instance.getNumExecutors()})")

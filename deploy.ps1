# PowerShell deployment script for BOMTest
$server = "141.164.45.32"
$username = "root"
$password = "n}1Xg{WmK.%f4pfz"
$remotePath = "/var/www/BOMTest"
$localPath = "."

# Create remote directory
Write-Host "Creating remote directory..."
$sshCommand = "echo '$password' | ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null ${username}@${server} 'mkdir -p $remotePath'"
Invoke-Expression $sshCommand

# Upload files using scp
Write-Host "Uploading files..."
$excludePatterns = @(
    "__pycache__",
    "*.pyc",
    "*.log",
    "uploads",
    ".git",
    "*.tmp"
)

# Create tar archive locally first
$tarFile = "BOMTest_deploy.tar.gz"
Write-Host "Creating archive..."
$tarCommand = "tar -czf $tarFile --exclude='.git' --exclude='__pycache__' --exclude='*.pyc' --exclude='*.log' --exclude='uploads' -C '$localPath' ."
Invoke-Expression $tarCommand

# Upload archive
Write-Host "Uploading archive..."
$scpCommand = "echo '$password' | scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null $tarFile ${username}@${server}:$remotePath/"
Invoke-Expression $scpCommand

# Extract on remote server
Write-Host "Extracting on remote server..."
$extractCommand = "echo '$password' | ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null ${username}@${server} 'cd $remotePath && tar -xzf $tarFile && rm $tarFile'"
Invoke-Expression $extractCommand

# Cleanup local archive
Remove-Item $tarFile -ErrorAction SilentlyContinue

Write-Host "Deployment complete!"

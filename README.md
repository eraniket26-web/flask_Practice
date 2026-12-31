# Flask Student Management Application – AWS CI/CD Deployment Documentation

## 1. Project Overview

This project uses GitHub Actions to automate testing, Docker image creation and pushing the image to Amazon Elastic Container Registry (ECR).

The application is deployed on an Ubuntu EC2 instance and connects to MongoDB Atlas.

### Architecture

```text
Developer
   |
   | Push code to GitHub
   v
GitHub Repository
   |
   v
GitHub Actions Workflow
   |
   +---- Job 1: Run Flask Tests
   |
   +---- Job 2: Build Docker Image
   |          |
   |          v
   |       Push Image to AWS ECR
   |
   +---- Job 3: Email Notification
   |
   v
EC2 Deployment
   |
   v
Pull Docker Image from ECR
   |
   v
Run Flask Container
   |
   v
MongoDB Atlas
```

### Project AWS details

| Resource | Configuration |
|---|---|
| AWS Region | `ap-south-1` |
| AWS Account ID | `525666468717` |
| ECR Repository | `flaskapp-repo` |
| EC2 Operating System | Ubuntu |
| Docker Image | `flaskapp-repo:latest` |
| Application Port | `5000` |
| Database | MongoDB Atlas |

ECR image URI:

`525666468717.dkr.ecr.ap-south-1.amazonaws.com/flaskapp-repo:latest`

---

## 2. Prerequisites

### 2.1 AWS resources

The following AWS resources are required:

**1. Amazon ECR**

Create an ECR repository named:

`flaskapp-repo`

This repository stores the Docker images built by GitHub Actions.

**2. Amazon EC2**

Launch an Ubuntu EC2 instance with:

- Ubuntu operating system.
- Appropriate instance type and storage.
- Docker Engine installed.
- Docker Compose plugin installed if using Docker Compose.
- Network connectivity to Amazon ECR and MongoDB Atlas.
- An IAM instance role with permission to pull images from ECR.

**3. MongoDB Atlas**

Create a MongoDB Atlas database and configure:

- Database name: `student_db`
- Database user and password.
- Network access rules allowing the EC2 instance to connect.
- Connection URI stored securely as an environment variable.

### 2.2 IAM permissions

Two separate AWS identities are used because GitHub Actions and EC2 have different responsibilities.

#### A. GitHub Actions IAM user

IAM user:

`github-actions-ecr-user`

Purpose: Allow GitHub Actions to authenticate with AWS and push Docker images to ECR.

Required permissions include:

| IAM permission | Purpose |
|---|---|
| `ecr:GetAuthorizationToken` | Authenticate with Amazon ECR |
| `ecr:BatchCheckLayerAvailability` | Check image layers |
| `ecr:InitiateLayerUpload` | Start uploading image layers |
| `ecr:UploadLayerPart` | Upload image layers |
| `ecr:CompleteLayerUpload` | Complete image layer uploads |
| `ecr:PutImage` | Push the image manifest |

The permissions should be restricted to the required ECR repository wherever possible. `ecr:GetAuthorizationToken` requires `Resource: "*"`.

The IAM user's access key and secret access key are stored in GitHub repository secrets, not in the source code.

#### B. EC2 IAM role

Attach an EC2 IAM role with the AWS managed policy:

`AmazonEC2ContainerRegistryReadOnly`

Purpose: Allow EC2 to authenticate with ECR and pull Docker images.

This avoids storing AWS access keys directly on the EC2 instance.

### 2.3 EC2 security group

Configure the EC2 security group to allow the required inbound traffic:

| Port | Protocol | Purpose |
|---|---|---|
| 22 | TCP | SSH administration |
| 5000 | TCP | Flask application access |

Restrict SSH access to trusted IP addresses. Restrict application access to the required users or network wherever possible.

---

## 3. Configuring GitHub Actions Secrets

GitHub Actions needs credentials to access AWS and send email notifications.

### 3.1 Where to configure secrets

1. Open the GitHub repository.
2. Navigate to **Settings**.
3. Select **Secrets and variables**.
4. Select **Actions**.
5. Click **New repository secret**.
6. Enter the secret name and its corresponding value.

### 3.2 Required repository secrets

| Secret name | Value / purpose |
|---|---|
| `AWS_ACCESS_KEY_ID` | Access key of the GitHub Actions IAM user |
| `AWS_SECRET_ACCESS_KEY` | Secret access key of the GitHub Actions IAM user |
| `MAIL_USERNAME` | Gmail account used to send notifications |
| `MAIL_PASSWORD` | Gmail App Password |
| `MAIL_TO` | Email address that receives pipeline notifications |

For an automated EC2 SSH deployment, configure these additional secrets:

| Secret name | Value / purpose |
|---|---|
| `EC2_HOST` | Public IP address or DNS name of EC2 |
| `EC2_USER` | Ubuntu login username, normally `ubuntu` |
| `EC2_SSH_KEY` | Private SSH key corresponding to the EC2 authorized public key |

**Important security practices:**

- Never commit credentials or `.env` files to GitHub.
- Never hardcode AWS access keys in YAML files.
- Use GitHub Secrets to store sensitive information.
- Use an EC2 IAM role instead of AWS access keys on EC2.
- Rotate credentials immediately if they are exposed.

---

## 4. How the Deployment Step Connects to EC2

### 4.1 Selected approach: SSH

SSH (Secure Shell) provides an encrypted connection between GitHub Actions and the EC2 instance.

For this learning project, SSH is the selected approach because the EC2 instance is already administered through SSH using the Ubuntu user.

The deployment process would work as follows:

1. GitHub Actions completes the testing stage.
2. The Docker image is built and pushed to Amazon ECR.
3. The deployment job reads the EC2 connection details from GitHub Secrets.
4. GitHub Actions establishes an SSH connection to EC2.
5. The remote deployment commands authenticate with ECR.
6. EC2 pulls the latest Docker image.
7. The existing application container is stopped and replaced with the new container.
8. The application becomes available on port 5000.

### 4.2 SSH authentication

GitHub Actions uses the following information:

- EC2 public IP address.
- Ubuntu username.
- Private SSH key.

The private key is stored in the `EC2_SSH_KEY` GitHub secret.

The corresponding public key must be authorized on the EC2 instance.

### 4.3 Why SSH was selected

| Reason | Explanation |
|---|---|
| Existing setup | The EC2 instance is already accessed through SSH. |
| Simplicity | SSH is straightforward to understand and implement in a learning project. |
| Remote execution | Commands can be executed directly on the EC2 instance. |
| Automation | GitHub Actions can trigger Docker deployment commands remotely. |

### 4.4 SSH security considerations

GitHub-hosted runners do not necessarily have a fixed outbound IP address. Therefore, allowing SSH access only from a developer's home IP may prevent GitHub Actions from connecting.

For a more secure production setup, AWS Systems Manager (SSM) is a strong alternative. It can execute remote commands without opening inbound SSH port 22, provided the EC2 instance has the SSM Agent, a suitable IAM role, and network connectivity to Systems Manager.

**Current implementation status:** The existing pipeline pushes images to ECR and sends notifications. Automated SSH deployment is a proposed next stage, not part of the currently completed pipeline.

---

## 5. Manual Deployment Procedure

If GitHub Actions is unavailable, the application can still be deployed manually using Docker and AWS CLI on the EC2 instance.

### Step 1: Connect to EC2

From your local terminal:

```bash
ssh -i your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP
```

### Step 2: Verify Docker installation

```bash
sudo docker --version
```

### Step 3: Authenticate with Amazon ECR

Run:

```bash
aws ecr get-login-password --region ap-south-1 | \
sudo docker login \
--username AWS \
--password-stdin 525666468717.dkr.ecr.ap-south-1.amazonaws.com
```

This command obtains an authentication token from AWS and uses it to log Docker into ECR.

The EC2 instance must have the appropriate IAM role attached.

### Step 4: Pull the latest Docker image

```bash
sudo docker pull \
525666468717.dkr.ecr.ap-south-1.amazonaws.com/flaskapp-repo:latest
```

This downloads the latest available image from ECR.

### Step 5: Stop and remove the existing container

```bash
sudo docker stop flask-student-app
```

```bash
sudo docker rm flask-student-app
```

If the container does not exist, Docker may report an error; verify the current container state before proceeding.

### Step 6: Start the new application container

Create or maintain an environment file at:

`/home/flask-app/.env`

It should contain the required application configuration, for example:

```env
MONGO_URI=your_mongodb_atlas_connection_string
SECRET_KEY=your_secure_secret_key
```

Protect the file and do not commit it to GitHub.

Run the new container:

```bash
sudo docker run -d \
--name flask-student-app \
--restart unless-stopped \
-p 5000:5000 \
--env-file /home/flask-app/.env \
525666468717.dkr.ecr.ap-south-1.amazonaws.com/flaskapp-repo:latest \
flask run --host=0.0.0.0 --port=5000
```

### Step 7: Verify the container

Check running containers:

```bash
sudo docker ps
```

Check application logs:

```bash
sudo docker logs flask-student-app
```

Test the application locally on EC2:

```bash
curl http://localhost:5000/hello
```

Expected response:

```text
Hi There!!
```

The web application can also be accessed through:

`http://YOUR_EC2_PUBLIC_IP:5000/`

This requires the EC2 security group to permit the relevant inbound traffic.

### Step 8: Troubleshooting

| Problem | What to check |
|---|---|
| ECR login fails | Check IAM role, AWS region and ECR permissions. |
| Docker pull fails | Verify repository name and image tag. |
| Container exits | Inspect `sudo docker logs flask-student-app`. |
| MongoDB connection fails | Verify MongoDB URI, credentials and Atlas network access. |
| Application is inaccessible | Check container status, port mapping and EC2 security group. |

---

## 6. Deployment Recovery Strategy

If GitHub Actions becomes unavailable:

1. Access the EC2 instance through SSH.
2. Authenticate with Amazon ECR using the EC2 IAM role.
3. Pull the latest available Docker image.
4. Stop and remove the old application container.
5. Start a new container using the updated image and existing environment configuration.
6. Verify the application using Docker logs and an HTTP request.

This manual procedure allows the application to be deployed without depending on GitHub Actions.

**Note:** The `latest` tag points to the most recently pushed image. For safer rollback, use commit-specific image tags and retain the previous working image in ECR.

---

## 7. Conclusion

The project demonstrates an automated CI/CD workflow using GitHub Actions, Docker and AWS services.

The pipeline performs:

- Automated Flask application testing.
- Docker image creation.
- Publishing images to Amazon ECR.
- Email notifications for pipeline success or failure.

The EC2 instance hosts the Flask application, while MongoDB Atlas provides database services.

The manual deployment procedure provides an alternative when the CI/CD pipeline is unavailable. Automated SSH deployment can be added as a future improvement.

---

© 2025 HeroX Private Limited. All rights reserved.
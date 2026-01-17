# CloudFormation アーキテクチャ解説

本環境はTerraformで構築したサーバーレスアーキテクチャをAWS CloudFormationで再構成したものです。  
Terraformの詳細な内容は下記リンクを参照してください。  
[Terraform ver](https://github.com/azamarassy/AWS-Terraform-CloudFront-S3-API-Gateway-Lambda)

## 概要

この構成はCloudFormationテンプレートを用いて作成しており、S3、CloudFront、API Gateway、Lambdaを使用して静的ウェブサイトとバックエンドAPIを構築します。  
Nested Stacks機能を利用して、テンプレートを分割しています。  
下記にTerraformでの記述との対応関係を示します。

## ファイル構成

| ファイル名 | 役割 | Terraform対応 |
| :--- | :--- | :--- |
| `main.yaml` | **ルートスタック**。他のスタックを呼び出す起点。 | `main.tf`, `variable.tf` |
| `backend.yaml` | **バックエンドスタック**。API GatewayとLambda関数を定義。 | `backend.tf`, `output.tf` |
| `frontend.yaml` | **フロントエンドスタック**。S3, CloudFront, ACM, WAF, Route 53を定義。 | `frontend.tf` |
| `lambda/backend.py` | Lambda関数のソースコード。 | `lambda/backend.py` |

### スタック間の連携

1.  次に、`main.yaml`は子スタックとして **`BackendStack`** (`backend.yaml`) をデプロイします。
2.  `BackendStack`のデプロイが完了すると、`main.yaml`はその出力（API GatewayのIDやAPIキーなど）を取得します。
3.  `main.yaml`は、`BackendStack`から取得した値と自身のパラメータを、子スタックである **`FrontendStack`** (`frontend.yaml`) にパラメータとして渡してデプロイします。

このようにして、スタック間でリソースの情報を安全に受け渡し、依存関係を管理しています。

---

## リソース対応表 (Terraform vs CloudFormation)

### バックエンド (`backend.yaml`)

`backend.tf`で定義されていたAPIとLambdaのリソースがここに集約されています。

| Terraformリソース | CloudFormationリソース | 備考 |
| :--- | :--- | :--- |
| `aws_iam_role` | `AWS::IAM::Role` | Lambdaの実行ロール |
| `aws_lambda_function` | `AWS::Lambda::Function` | `ZipFile`プロパティでコードをインライン化 |
| `aws_api_gateway_rest_api` | `AWS::ApiGateway::RestApi` | REST APIの定義 |
| `aws_api_gateway_resource` | `AWS::ApiGateway::Resource` | `/data` パスの作成 |
| `aws_api_gateway_method` | `AWS::ApiGateway::Method` | `GET` メソッドとLambda統合設定を含む |
| `aws_api_gateway_deployment` | `AWS::ApiGateway::Deployment` | `DependsOn`でメソッド変更時の再デプロイを制御 |
| `aws_api_gateway_stage` | `AWS::ApiGateway::Stage` | `prod` ステージ |
| `aws_api_gateway_api_key` | `AWS::ApiGateway::ApiKey` | APIキー |
| `aws_api_gateway_usage_plan` | `AWS::ApiGateway::UsagePlan` | 使用量プランとスロットリング設定 |

### フロントエンド (`frontend.yaml`)

`frontend.tf`で定義されていた静的サイトホスティングとCDNのリソースがここに集約されています。

| Terraformリソース | CloudFormationリソース | 備考 |
| :--- | :--- | :--- |
| `aws_s3_bucket` | `AWS::S3::Bucket` | 静的コンテンツ配信用バケット |
| `aws_s3_bucket_policy` | `AWS::S3::BucketPolicy`| OAC経由でCloudFrontからのアクセスを許可 |
| `aws_cloudfront_origin_access_control` | `AWS::CloudFront::OriginAccessControl` | S3へのセキュアなアクセスのための仕組み |
| `aws_wafv2_web_acl` | `AWS::WAFv2::WebACL` | CloudFrontに適用するWAF |
| `aws_acm_certificate` | `AWS::CertificateManager::Certificate`| CloudFront用のSSL証明書 |
| `aws_cloudfront_distribution` | `AWS::CloudFront::Distribution` | S3とAPI Gatewayをオリジンに持つCDN |
| `aws_route53_record` | `AWS::Route53::RecordSetGroup` | CloudFrontへのエイリアスレコードとACMのDNS検証レコードをまとめて定義 |

---

## デプロイ方法

この構成はローカルのテンプレートファイルを参照しているため、デプロイには`aws cloudformation` CLIの`package`コマンドと`deploy`コマンドを使用する必要があります。

**注意:** `frontend.yaml`はCloudFrontに紐づくACM証明書とWAFを作成するため、スタック全体を **`us-east-1`** リージョンにデプロイする必要があります。

**デプロイコマンド例:**

1.  **パッケージング:**
    ローカルのテンプレートとコードをS3にアップロードし、S3のパスに変換された新しいテンプレート `packaged.yaml` を生成します。
    ```sh
    # S3バケットは事前に作成しておく必要があります
    aws cloudformation package \
       --template-file main.yaml \
       --s3-bucket <YOUR_S3_BUCKET_NAME> \
       --output-template-file packaged.yaml \
       --region us-east-1
    ```

2.  **デプロイ:**
    パッケージングされたテンプレートを使用してスタックを作成・更新します。
    ```sh
    aws cloudformation deploy \
       --template-file packaged.yaml \
       --stack-name my-application-stack \
       --capabilities CAPABILITY_IAM \
       --parameter-overrides DomainName=your-domain.com BucketName=your-unique-bucket-name \
       --region us-east-1
    ```

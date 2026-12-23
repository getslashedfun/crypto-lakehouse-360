"""Grava um arquivo de texto na landing: pasta do PC, volume do Databricks ou S3."""
from pathlib import Path


def salvar_texto(base, caminho, texto):
    """Cria um arquivo NOVO em base/caminho. Se ele já existir, dá erro."""
    base = str(base)
    if base.startswith("s3://"):
        return salvar_no_s3(base, caminho, texto)

    arquivo = Path(base) / caminho
    arquivo.parent.mkdir(parents=True, exist_ok=True)   # parent = a pasta onde o arquivo fica
    with open(arquivo, "x", encoding="utf-8") as f:     # "x" = só cria, nunca sobrescreve
        f.write(texto)
    return arquivo


def salvar_no_s3(base, caminho, texto):
    """base = "s3://nome-do-bucket/landing" """
    import boto3    # SDK da AWS; importado aqui para só ser exigido por quem usa S3

    bucket, _, prefixo = base.removeprefix("s3://").partition("/")   # separa bucket e "pasta"
    chave = f"{prefixo}/{caminho}".lstrip("/")          # no S3, o caminho inteiro é a chave do objeto
    boto3.client("s3").put_object(
        Bucket=bucket,
        Key=chave,
        Body=texto.encode("utf-8"),
        IfNoneMatch="*",                                # só grava se a chave ainda não existir
    )
    return f"s3://{bucket}/{chave}"
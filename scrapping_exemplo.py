import csv
import os
import time

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# Criar pasta de imagens com nome padronizado
img_folder = os.path.join(os.getcwd(), "imagens")
os.makedirs(img_folder, exist_ok=True)

# Lista para evitar EANs duplicados
ean_set = set()

# Configurar o Selenium para abrir o navegador
options = webdriver.ChromeOptions()
driver = webdriver.Chrome(options=options)

# Função para baixar imagens via Selenium
def download_images(ean, image_urls):
    for i, img_url in enumerate(image_urls):
        nome_arquivo = f"{ean}.jpg" if i == 0 else f"{ean}_{i + 1}.jpg"
        caminho_completo = os.path.join(img_folder, nome_arquivo)

        if os.path.exists(caminho_completo):
            print(f"Imagem já existe: {nome_arquivo}, pulando download.")
            continue

        try:
            driver.get(img_url)  # Acessa a imagem pelo navegador
            time.sleep(3)  # Espera carregar
            with open(caminho_completo, "wb") as img_file:
                img_file.write(driver.get_screenshot_as_png())  # Salva a imagem como captura de tela
            print(f"Imagem salva via Selenium: {nome_arquivo}")
        except Exception as e:
            print(f"Erro ao salvar {nome_arquivo}: {e}")

# Função para buscar os dados do produto
def get_product_data(ean):
    if ean in ean_set:
        print(f"EAN duplicado ignorado: {ean}")
        return None
    ean_set.add(ean)

    url = f"https://www.farmaciamonica.com.br/{ean}"
    print(f"Acessando: {url}")
    driver.get(url)

    # Inicializa product_name para garantir que esteja sempre definido
    product_name = ""

    try:
        # Esperar o carregamento completo da página
        print("Aguardando carregamento completo da página...")
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.TAG_NAME, "body")))

        # Verificar se o produto existe antes de continuar
        try:
            # Captura do nome do produto (ajustado para o HTML mais recente se necessário)
            product_name_element = WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.XPATH, "//div[@class='row no-gutters nome']/h1"))
            )
            product_name = product_name_element.text
        except:
            print(f"Produto não encontrado para EAN {ean}. Ignorando entrada.")
            return None

        try:
            product_title = ean

            # Capturar a descrição completa do novo local
            try:
                description_element = driver.find_element(By.XPATH, "//div[@class='accordion descricao']//div[@class='texto']")
                descriptionProducts = description_element.text.strip()
            except:
                print(f"Descrição completa não encontrada para EAN {ean}.")
                descriptionProducts = "" # Atribui string vazia se a descrição não for encontrada

            marca_fabricante = driver.find_element(By.XPATH, "//span[contains(text(),'Marca:')]/a").text

            # Capturar categorias da estrutura breadcrumb
            category_elements = driver.find_elements(By.XPATH, "//ul[@itemtype='http://schema.org/BreadcrumbList']//li[@itemprop='itemListElement']//span[@itemprop='name']")
            # Filtra 'Página Inicial' e o último item (que é o nome do produto)
            categories_list = [el.text for el in category_elements if el.text.strip() != 'Página Inicial' and el.text.strip() != product_name]
            categories = " / ".join(categories_list)


            # Captura do preço corrigido
            try:
                price_element = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, "//div[@class='priceContainer']/span[@class='sale-price']/strong")))
                price_text = price_element.text.replace("R$", "").replace(",", ".").strip()
                price = price_text  # Mantendo o valor real do site
            except:
                print(f"Preço não encontrado para EAN {ean}.")
                price = "N/A"

            # Captura da Advertência
            try:
                advertencia_element = driver.find_element(By.XPATH, "//div[contains(@class, 'font-semibold text-zinc-500')]")
                advertencia = advertencia_element.text.strip()
            except:
                print(f"Advertência não encontrada para EAN {ean}.")
                advertencia = ""

            # Capturar tags do produto
            try:
                tags_elements = driver.find_elements(By.XPATH, "//div[contains(@class, 'tags-produto')]")
                productTags = ";".join([tag.text for tag in tags_elements]) if tags_elements else ";".join(categories.split(" / "))
            except:
                print(f"Tags não encontradas para EAN {ean}.")
                productTags = ";".join(categories.split(" / "))

            # Capturar ID da Categoria
            try:
                category_id_element = driver.find_element(By.XPATH, "//meta[@name='categoryId']")
                categoryId = category_id_element.get_attribute("content")
            except:
                print(f"ID da categoria não encontrado para EAN {ean}.")
                categoryId = ""

            # Capturar todas as imagens disponíveis, priorizando data-image-big
            image_elements = driver.find_elements(By.XPATH, "//img[contains(@class, 'image') and contains(@class, 'ezZoom-small')]")
            
            image_urls = []
            for img_el in image_elements:
                big_image_url = img_el.get_attribute("data-image-big")
                if big_image_url:
                    image_urls.append(big_image_url)
                else:
                    image_urls.append(img_el.get_attribute("src"))
            
            download_images(ean, image_urls)

            # Garantir que a URL das imagens esteja separada por ";"
            imageUrl = ";".join(image_urls) if image_urls else ""

            # Extração de metatags
            soup = BeautifulSoup(driver.page_source, "html.parser")
            seo_keyword = soup.find("meta", attrs={"name": "keywords"})["content"] if soup.find("meta", attrs={"name": "keywords"}) else ";".join(product_name.split(" "))
            meta_title = soup.find("title").text if soup.find("title") else ""
            meta_tag_description = f"Descubra o {product_name} da marca {marca_fabricante}, disponível em nossa loja!"
            meta_tag_keywords = seo_keyword

            return [ean, product_name, product_title, descriptionProducts, productTags, categoryId, categories, marca_fabricante,
                            imageUrl, price, advertencia, seo_keyword, meta_title, meta_tag_description, meta_tag_keywords, "farmaciamonica"]

        except Exception as e:
            print(f"Erro ao buscar detalhes do produto para EAN {ean}: {e}")
            return None

    except Exception as e:
        print(f"Erro ao buscar dados para EAN {ean}: {e}")
        return None

# Ler lista de EANs do arquivo correto
with open("ean_farmaciamonica.txt", "r") as file:
    eans = [line.strip() for line in file.readlines()]

# Criar e escrever no CSV
csv_filename = "saida_farmaciamonica.csv"
print(f"Criando arquivo CSV: {csv_filename}")

with open(csv_filename, "w", newline="", encoding="utf-8") as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(["ean", "productName", "productTitle", "descriptionProducts", "productTags",
                     "categoryId", "categories", "marcaFabricante", "imageUrl", "price", "advertencia",
                     "seoKeyword", "metaTitle", "metaTagDescription", "metaTagKeywords", "rede"])

    for ean in eans:
        data = get_product_data(ean)
        if data:
            writer.writerow(data)
            print(f"Dados salvos para {ean}")

driver.quit()
print("Processo concluído!")

import PyPDF2

def extract_pdf_content(pdf_path):
    try:
        with open(pdf_path, 'rb') as pdf_file:
            reader = PyPDF2.PdfReader(pdf_file)
            print(f'PDF页数: {len(reader.pages)}')
            
            # 提取前5页内容
            for i in range(min(5, len(reader.pages))):
                page = reader.pages[i]
                print(f'\n第{i+1}页内容:')
                print(page.extract_text())
                print('-' * 80)
                
    except Exception as e:
        print(f'错误: {e}')

if __name__ == '__main__':
    extract_pdf_content('PKPMAPI5.0参考手册.pdf')